"""Tách rule chạy được trên trình duyệt và rule cần spaCy. CHỈ dùng dev.

Kiểm bằng thực nghiệm: chạy từng rule với tokenizer trống (không tagger/parser) rồi so với pipeline đầy đủ.
A  = vị trí và gợi ý giống hệt; A* = vị trí giống hệt nhưng gợi ý có nhánh cần POS; B = vị trí khác hoặc rule cần parser.
"""
import gzip, json, re, shutil, subprocess, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

def work(rows):
    import spacy
    from linter import Linter, diagnostics
    from linter.matchers import Context
    L, blank, out = Linter(), spacy.blank("en"), defaultdict(Counter)
    for text, task in rows:
        stats = diagnostics.compute(text, task)
        full, bare = Context(L.nlp(text), text, stats), Context(blank(text), text, stats)
        for r in L.rules:
            x = {(a, b): s for a, b, s, *_ in r.run(full)}
            try:
                y = {(a, b): s for a, b, s, *_ in r.run(bare)}
            except Exception:
                out[r.id]["needs_parser"] += 1; y = {}
            c = out[r.id]
            c["full"] += len(x); c["bare"] += len(y); c["same_span"] += len(x.keys() & y.keys())
            c["same_fix"] += sum(x[k] == y[k] for k in x.keys() & y.keys())
    return {k: dict(v) for k, v in out.items()}

def uses_model(rule):
    """Matcher có đọc nhãn POS/dependency/lemma không."""
    import inspect
    from linter.matchers import MATCHERS
    if rule["matcher"]["type"] == "regex":
        return bool(rule["matcher"].get("pos_not"))
    f = MATCHERS.get(rule["matcher"].get("fn"))
    return bool(f and re.search(r"\b(?:tag_|pos_|dep_|lemma_|sents|sent)\b", inspect.getsource(f)))

def payload():
    """Dữ liệu tối thiểu để chạy nhóm A: từ điển + tần suất lượng tử hóa + danh từ riêng SCOWL + rules bank."""
    from wordfreq import zipf_frequency
    from linter.spelling import MIN_CAND_ZIPF, dictionary, proper_nouns
    d = dictionary()
    z = {w: zipf_frequency(w, "en") for w in d}
    # mã một ký tự: 0 = hiếm, còn lại = zipf theo bước 0,1
    lex = "\n".join(w + (chr(33 + round((z[w] - 2) * 10)) if z[w] >= MIN_CAND_ZIPF else "") for w in sorted(d))
    proper = "\n".join(sorted(w for w in proper_nouns() if len(w) >= 5 and zipf_frequency(w, "en") >= 2.8))
    bank = json.loads((ROOT / "linter/data/rules_bank.json").read_text(encoding="utf-8"))
    slim = [{k: v for k, v in r.items() if k in ("rule_id", "tier", "severity", "matcher", "suggest", "explanation_vi")} for r in bank["rules"]]
    parts = {"dictionary_with_zipf": lex, "proper_nouns_scowl": proper, "rules_bank_slim": json.dumps(slim, ensure_ascii=False, separators=(",", ":"))}
    size = {k: {"raw_kb": round(len(v.encode()) / 1024, 1), "gzip_kb": round(len(gzip.compress(v.encode(), 9)) / 1024, 1)} for k, v in parts.items()}
    size["total"] = {u: round(sum(x[u] for x in size.values()), 1) for u in ("raw_kb", "gzip_kb")}
    return size, len(d), proper.count("\n") + 1

def js_regex(bank):
    if not shutil.which("node"):
        return None
    pats = {r["rule_id"]: r["matcher"]["pattern"] for r in bank["rules"] if r["matcher"]["type"] == "regex"}
    code = "const p=JSON.parse(require('fs').readFileSync(0));const o={};for(const k in p){try{new RegExp(p[k],'gu')}catch(e){try{new RegExp(p[k],'g');o[k]='chỉ chạy khi bỏ cờ u'}catch(e2){o[k]=String(e2)}}}console.log(JSON.stringify(o))"
    r = subprocess.run(["node", "-e", code], input=json.dumps(pats), capture_output=True, text=True, check=True)
    return {"patterns": len(pats), "problems": json.loads(r.stdout)}

if __name__ == "__main__":
    rows = [(r["essay_text"], r["task_type"]) for r in map(json.loads, open(ROOT / "corpus/annotated_edits_v1.jsonl", encoding="utf-8")) if r["split"] == "dev"]
    tot = defaultdict(Counter)
    with ProcessPoolExecutor(6) as ex:
        for part in ex.map(work, [rows[i::12] for i in range(12)]):
            for k, v in part.items():
                tot[k].update(v)
    bank = json.loads((ROOT / "linter/data/rules_bank.json").read_text(encoding="utf-8"))
    hits = Counter(h["rule_id"] for h in json.load(open(ROOT / "work/hits_engine_dev.json", encoding="utf-8")) if h["src"] == "essay")
    rules = {}
    for r in bank["rules"]:
        c = tot[r["rule_id"]]
        same = c["full"] == c["bare"] == c["same_span"] and not c["needs_parser"]
        rules[r["rule_id"]] = {"group": "B" if not same or uses_model(r) and c["full"] < 10 else "A*" if uses_model(r) or c["same_fix"] != c["full"] else "A", "severity": r["severity"], "matcher": r["matcher"]["type"],
                               "dev_alerts": hits[r["rule_id"]], "raw_full": c["full"], "raw_without_model": c["bare"], "raw_same_span": c["same_span"], "same_fix": c["same_fix"]}
    share = {}
    for s in ("error", "warn", "info"):
        n = Counter(); m = Counter()
        for v in rules.values():
            if v["severity"] == s:
                n[v["group"]] += v["dev_alerts"]; m[v["group"]] += 1
        share[s] = {"alerts": dict(n), "rules": dict(m), "browser_share": round((n["A"] + n["A*"]) / sum(n.values()), 4)}
    size, nd, nc = payload()
    import en_core_web_sm
    model = Path(en_core_web_sm.__file__).parent
    out = {"split": "dev", "essays": len(rows), "rules_version": bank["version"], "share": share, "payload": size, "dictionary_words": nd, "extra_common_words": nc,
           "spacy_model_mb": round(sum(p.stat().st_size for p in model.rglob("*") if p.is_file()) / 2**20, 1), "js_regex_check": js_regex(bank), "rules": rules}
    (ROOT / "reports/browser_split.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rules"}, ensure_ascii=False, indent=1))
    for g in ("A", "A*", "B"):
        print(g, ", ".join(f"{k}({v['dev_alerts']})" for k, v in rules.items() if v["group"] == g))
    for k, v in rules.items():
        if v["group"] == "B": print("  ", k, v["raw_full"], v["raw_without_model"], v["raw_same_span"])
