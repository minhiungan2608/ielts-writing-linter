"""So từng cảnh báo giữa Python (tokenizer trống, không model) và JS. Không in câu nào của corpus.

    python scripts/41_js_parity.py [--dev N]     # mặc định: toàn bộ dev
"""
import argparse, json, random, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
FIELDS = ("rule_id", "tier", "severity", "matched_text", "suggestion", "suggestions", "auto_fix", "explanation_vi", "start_char", "end_char")

def python_side(jobs):
    import spacy
    from linter import Linter
    split = json.loads((ROOT / "reports/browser_split.json").read_text(encoding="utf-8"))["rules"]
    engine = Linter(nlp=spacy.blank("en"))
    engine.rules = [r for r in engine.rules if split[r.id]["group"] != "B"]
    return [{**engine.lint(*j), "tokens": [[t.idx, t.text] for t in engine.nlp(j[0])]} for j in jobs]

def js_side(jobs):
    data = "".join(json.dumps(j) + "\n" for j in jobs)
    r = subprocess.run(["node", str(ROOT / "js/node.mjs")], input=data, capture_output=True, encoding="utf-8", check=True)
    return [json.loads(x) for x in r.stdout.split("\n") if x]

def differences(job, py, js):
    text, out = job[0], []
    for k in ("task_type", "rules_version"):
        if py[k] != js[k]: out.append(f"{k}: {py[k]} != {js[k]}")
    raw = text.encode("utf-16-le")
    js_diag = dict(js["diagnostics"])
    js_diag["repeated_words"] = [{k: v for k, v in item.items() if k != "spans_utf16"} for item in js["diagnostics"]["repeated_words"]]
    js_diag["long_sentences"] = [{k: v for k, v in item.items() if k not in ("start_utf16", "end_utf16")} for item in js["diagnostics"]["long_sentences"]]
    if py["diagnostics"] != js_diag:
        out.append(f"diagnostics: {py['diagnostics']} != {js_diag}")
    for item in js["diagnostics"]["repeated_words"]:
        for a, b in item["spans_utf16"]:
            if raw[2 * a:2 * b].decode("utf-16-le").lower() != item["word"]:
                out.append(f"utf16 repeated_words {item['word']}")
    for item in js["diagnostics"]["long_sentences"]:
        if raw[2 * item["start_utf16"]:2 * item["end_utf16"]].decode("utf-16-le") != text[item["start_char"]:item["end_char"]]:
            out.append("utf16 long_sentences")
    a = [{k: i[k] for k in FIELDS} for i in py["issues"]]; b = [{k: i[k] for k in FIELDS} for i in js["issues"]]
    if a != b: out.append(f"issues: chỉ Python {[(x['rule_id'], x['start_char'], x['suggestions']) for x in a if x not in b][:3]}, chỉ JS {[(x['rule_id'], x['start_char'], x['suggestions']) for x in b if x not in a][:3]}")
    if py["tokens"] != js["tokens"]:
        n = next((n for n, (x, y) in enumerate(zip(py["tokens"], js["tokens"])) if x != y), -1)
        out.append(f"token khác từ vị trí {n}")
    for i in js["issues"]:
        if raw[2 * i["start_utf16"]:2 * i["end_utf16"]].decode("utf-16-le") != i["matched_text"]: out.append(f"utf16 {i['rule_id']}")
    return out

def compare(jobs, workers=1):
    if workers == 1:
        return [(n, d) for n, x in enumerate(zip(jobs, python_side(jobs), js_side(jobs))) if (d := differences(*x))]
    parts = [range(i, len(jobs), workers) for i in range(workers)]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(compare, [[jobs[k] for k in p] for p in parts]))
    return [(p[n], d) for p, r in zip(parts, res) for n, d in r]

WORDS = ("the a an of to in is are was were be it its it's it’s don't didn’t can't i i'm they we goverment enviroment rised choosed sligh rasing whant theirs people "
         "kids children alot however, therefore overall, firstly, in term of despite of reached to 40% 20 millions 1,5% 45.6% $1.5m 1990s 20-year-old 65 years old "
         "from 20% to 30% by 10% between 1990 to 2005 happened is happened are also remained has rised was rised did not choosed english vietnam e.g. i.e. etc. Dr. p.m. 10a.m. "
         "well-known and/or U.S. Ph.D. 'cause :) ;-) http://a.example/x?y=1 mail@x.example naïve café résumé façade goverméntt straße İstanbul ﬁne 𝓰𝓸𝓿 政府 😀 👩‍👩‍👧 e\u0301t more better "
         "informations equipments in my opinion, i think table chart the given graph shows information about analyse behaviour favourte travelled centre becuase recieve").split(" ")
SEPS = [" "] * 14 + ["  ", "\n", "\n\n", "\r\n", "\t", "\u00a0", "\u2009", "\u200b", ", ", " , ", ". ", ".", "! ", "? ", "; ", ": ", "—", " – ", "-", "/", "…", "...", '" ', " “", "” ", "’ ", "'", ") ", " (", "\x1c", "\x85", "\u2028"]

def fuzz(n, seed=20261227):
    r = random.Random(seed)
    def text():
        s = "".join(r.choice(WORDS) + r.choice(SEPS) for _ in range(r.randint(1, 90)))
        return s.capitalize() if r.random() < .3 else s.title() if r.random() < .1 else s
    return [(text(), r.choice(["TASK_1", "TASK_2"])) for _ in range(n)]

def typos(n, seed=20261227, per_text=20):
    """Từ thông dụng bị làm sai 1-2 chỗ: soi kỹ việc xếp hạng gợi ý chính tả."""
    from linter.spelling import dictionary, zipf
    r = random.Random(seed); pool = sorted(w for w in dictionary() if len(w) > 4 and w.isascii() and zipf(w) >= 3.3)
    def spoil(w):
        for _ in range(r.choice((1, 1, 1, 2))):
            i = r.randrange(len(w) - 1); c = r.choice("aeioursntlchdpmgyé")
            w = r.choice((w[:i] + w[i + 1:], w[:i] + c + w[i:], w[:i] + c + w[i + 1:], w[:i] + w[i + 1] + w[i] + w[i + 2:], w[:i] + w[i] + w[i:]))
        return w
    words = [spoil(r.choice(pool)) for _ in range(n)]
    return [(" ".join(words[i:i + per_text]), "TASK_2") for i in range(0, n, per_text)]

def handmade():
    import test_rules, test_stress
    texts = list(test_stress.EDGE.values()) + [x[1] for x in test_rules.POSITIVE] + test_rules.NEGATIVE + [f"People discussed the {w} at length." for w in test_rules.UK_US]
    return [(t, task) for t in texts for task in ("TASK_1", "TASK_2")]

def dev(n=None):
    with open(ROOT / "corpus/annotated_edits_v1.jsonl", encoding="utf-8") as f:
        rows = [r for r in map(json.loads, f) if r["split"] == "dev"]
    if n: rows = random.Random(20261227).sample(rows, n)
    return [(r[k], r["task_type"]) for r in rows for k in ("essay_text", "upgraded_text") if r[k]]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dev", type=int); a = ap.parse_args()
    bad = 0
    for name, jobs in (("tự viết", handmade()), ("ngẫu nhiên", fuzz(6000)), ("từ sai chính tả", typos(6000)), ("dev", dev(a.dev))):
        diff = compare(jobs, 6); bad += len(diff)
        print(f"{name}: {len(jobs) - len(diff)}/{len(jobs)} văn bản khớp hoàn toàn")
        for n, d in diff[:8]: print("  ", n, d if name == "dev" else (d, jobs[n][0][:160]))
    sys.exit(bool(bad))
