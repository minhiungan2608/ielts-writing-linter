"""Đo linter nguyên trạng trên W&I+LOCNESS dev (350 bài). CHỈ ĐỂ ĐO: không rút rule/từ vựng từ bộ này.

Dữ liệu phi thương mại, không phân phối lại: tự tải wi+locness_v2.1.bea19.tar.gz từ
https://www.cl.cam.ac.uk/research/nl/bea2019st/ rồi giải nén vào corpus/external/.
reports/wi_locness_benchmark.json chỉ có số tổng hợp; câu trích nằm ở corpus/external/ (đã gitignore).
"Trùng" = khoảng ký tự của cảnh báo giao với một chỗ người chấm sửa.
"""
import csv, importlib.util, json, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from linter import Linter  # noqa: E402
from linter.diagnostics import words  # noqa: E402
_s = importlib.util.spec_from_file_location("bench", ROOT / "scripts/20_benchmark_eval.py")
bench = importlib.util.module_from_spec(_s); _s.loader.exec_module(bench)
SRC = ROOT / "corpus/external/wi+locness/json"

def hits(edits, s, e):
    # chèn (a == b) tính cả khi nằm sát mép cảnh báo
    return [x for x in edits if (s <= x[0] <= e if x[0] == x[1] else x[0] < e and x[1] > s)]

def group(rule):
    return "diag.length" if rule == "diag.length" else "lex.spelling" if rule == "lex.spelling" else "other"

def main():
    before = bench.code_hash()
    L = Linter()
    docs, words_n, covered, chars, docs_err = Counter(), Counter(), Counter(), Counter(), Counter()
    cnt, rules = defaultdict(Counter), defaultdict(Counter)
    rows = []
    for lv in "ABCN":
        for r in map(json.loads, open(SRC / f"{lv}.dev.json", encoding="utf-8")):
            text, edits = r["text"], r["edits"][0][1]
            docs[lv] += 1; words_n[lv] += len(words(text)); chars[lv] += len(text)
            covered[lv] += len({i for a, b, _ in edits for i in range(a, b)})
            res = L.lint(text, "TASK_2")
            docs_err[lv] += any(i["severity"] == "error" and i["rule_id"] != "diag.length" for i in res["issues"])
            for i in res["issues"]:
                sev, g, s, e = i["severity"], group(i["rule_id"]), i["start_char"], i["end_char"]
                h = hits(edits, s, e) if e > s else []
                c = cnt[lv, sev, g]; c["n"] += 1; c["hit"] += bool(h)
                same = any(x[2] and i["suggestion"] and i["suggestion"].lower() in x[2].lower() for x in h)
                c["same_fix"] += same
                rules[i["rule_id"], sev]["n"] += 1; rules[i["rule_id"], sev]["hit"] += bool(h)
                rules[i["rule_id"], sev][lv] += 1
                if e > s and sev != "info":
                    rows.append({"level": lv, "doc_id": r["id"], "severity": sev, "rule_id": i["rule_id"], "overlap": int(bool(h)),
                                 "same_fix": int(same), "matched_text": i["matched_text"], "suggestion": i["suggestion"] or "",
                                 "human": " || ".join(f"{text[a:b]} -> {c}" for a, b, c in h),
                                 "context": bench.context(text, i, res["diagnostics"])})
    assert sum(docs.values()) == 350 and before == bench.code_hash()
    out = {"linter_sha256_16": before, "rules_version": L.bank["version"],
           "levels": {lv: {"docs": docs[lv], "words": words_n[lv], "docs_with_error_excl_length": docs_err[lv],
                           "edited_char_share": round(covered[lv] / chars[lv], 3),
                           "alerts": {f"{s}/{g}": dict(cnt[lv, s, g]) for s in ("error", "warn", "info")
                                      for g in ("diag.length", "lex.spelling", "other") if cnt[lv, s, g]}} for lv in "ABCN"},
           "rules": {f"{r}/{s}": dict(c) for (r, s), c in sorted(rules.items(), key=lambda x: -x[1]["n"])}}
    (ROOT / "reports/wi_locness_benchmark.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    rows.sort(key=lambda x: (x["overlap"], x["severity"], x["rule_id"], "NCBA".index(x["level"])))
    with open(ROOT / "corpus/external/wi_locness_alerts.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    print(json.dumps(out, ensure_ascii=False))
    for x in rows:
        if x["severity"] == "error" and not x["overlap"] or x["level"] == "N":
            print(x["level"], x["severity"], x["rule_id"], x["overlap"], "|", x["suggestion"], "|", x["human"][:80], "|", x["context"][:330])

if __name__ == "__main__":
    main()
