"""Benchmark eval, mỗi phiên bản chạy ĐÚNG 1 LẦN (tên file mang số phiên bản). Dùng --dry-run để thử toàn bộ đường ống trên 120 bài dev."""
import argparse, csv, hashlib, json, platform, sys, time
from collections import Counter
from pathlib import Path
from statistics import mean, median
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from linter import Linter  # noqa: E402
from linter.diagnostics import sentence_spans, words  # noqa: E402

COLS = ["alert_id", "doc_id", "rule_id", "sentence_context", "matched_text", "suggestion", "suggestions", "explanation_vi", "verdict"]

def context(text, issue, stats):
    a, b = issue["start_char"], issue["end_char"]
    if a == b:
        return f"(Cả bài) {stats['word_count']} từ, tối thiểu {stats['min_words']} từ."
    spans = [(s, e) for s, e in sentence_spans(text) if e > a and s < b]
    s, e = (min(spans[0][0], a), max(spans[-1][1], b)) if spans else (max(0, a - 80), min(len(text), b + 80))
    return " ".join((text[s:a] + "【" + text[a:b] + "】" + text[b:e]).split())

def md_cell(x):
    return " ".join(str(x).split()).replace("\\", "\\\\").replace("|", "\\|").replace("*", "\\*").replace("_", "\\_").replace("<", "&lt;") or " "

def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(q * (len(xs) - 1)))]

def code_hash():
    h = hashlib.sha256()
    for p in sorted((ROOT / "linter").rglob("*")):
        if p.suffix in (".py", ".json", ".gz"):
            h.update(p.relative_to(ROOT).as_posix().encode() + p.read_bytes())
    return h.hexdigest()[:16]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--round", type=int, default=1, help="2 = lần đo cuối sau vòng vá bổ sung")
    args = ap.parse_args(); dry = args.dry_run
    version = json.loads((ROOT / "linter/data/rules_bank.json").read_text(encoding="utf-8"))["version"]
    tag = "_v" + version.replace(".", "") + (f"_r{args.round}" if args.round > 1 else "")
    split, out = ("dev", ROOT / "work/dryrun") if dry else ("eval", ROOT / "reports")
    out.mkdir(exist_ok=True)
    result_path = out / f"eval_benchmark{tag}.json"
    if not dry and result_path.exists():
        sys.exit(f"DỪNG: eval đã chạy ({result_path}). Không chạy lại để giữ tính độc lập của tập eval.")
    rows = [r for r in map(json.loads, open(ROOT / "corpus/annotated_edits_v1.jsonl", encoding="utf-8")) if r["split"] == split]
    rows = rows[:120] if dry else rows
    assert len(rows) == 120, len(rows)
    t = time.perf_counter(); L = Linter(); L.lint("Warm up. This is a test.", "TASK_2"); cold = time.perf_counter() - t
    lat, runs = [], []
    for r in rows:
        t = time.perf_counter(); res = L.lint(r["essay_text"], r["task_type"]); lat.append((time.perf_counter() - t) * 1000)
        runs.append((r, res))
    clean = [(r, L.lint(r["upgraded_text"], r["task_type"])) for r in rows if r["upgraded_text"]]
    def tally(rs):
        issues = [i for _, x in rs for i in x["issues"]]
        text_key = "essay_text" if rs is runs else "upgraded_text"
        nw = sum(len(words(r[text_key])) for r, _ in rs)
        sev = Counter(i["severity"] for i in issues)
        return {"docs": len(rs), "words": nw, "by_severity": {s: sev[s] for s in ("error", "warn", "info")},
                "per_1000_words": {s: round(1000 * sev[s] / nw, 3) for s in ("error", "warn", "info")},
                "docs_with": {s: sum(any(i["severity"] == s for i in x["issues"]) for _, x in rs) for s in ("error", "warn", "info")},
                "by_rule": dict(Counter(i["rule_id"] for i in issues).most_common())}
    report = {"split": split, "rules_version": L.bank["version"], "code_sha256_16": code_hash(), "machine": platform.machine(),
              "python": platform.python_version(),
              "latency_ms": {"p50": round(median(lat), 1), "mean": round(mean(lat), 1), "p95": round(pct(lat, .95), 1), "max": round(max(lat), 1), "cold_start": round(cold * 1000)},
              "essay_text": tally(runs), "upgraded_text": tally(clean),
              "upgraded_text_alerts": [{"doc_id": r["doc_id"], "rule_id": i["rule_id"], "severity": i["severity"], "context": context(r["upgraded_text"], i, x["diagnostics"])}
                                       for r, x in clean for i in x["issues"] if i["severity"] != "info"]}
    result_path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    alerts = [{"doc_id": r["doc_id"], "rule_id": i["rule_id"], "sentence_context": context(r["essay_text"], i, x["diagnostics"]),
               "matched_text": i["matched_text"], "suggestion": i["suggestion"] or "", "suggestions": " / ".join(i["suggestions"]), "explanation_vi": i["explanation_vi"], "verdict": ""}
              for r, x in runs for i in x["issues"] if i["severity"] == "error"]
    # diag.length kiểm chứng bằng phép đếm nên để cuối; các rule khác xếp theo nhóm cho dễ chấm
    alerts.sort(key=lambda x: (x["rule_id"].startswith("diag."), x["rule_id"], x["doc_id"]))
    for n, x in enumerate(alerts, 1):
        x["alert_id"] = f"E{n:03}"
    with open(out / f"eval_human_review{tag}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(alerts)
    md = [f"# Chấm tay cảnh báo `error` trên eval ({len(alerts)} cảnh báo)", "",
          f"Điền `TP`, `FP` hoặc `DEBATABLE` vào cột `verdict` của file `eval_human_review{tag}.csv` (script chấm điểm đọc CSV, không đọc file này).",
          "Phần bị bắt nằm trong 【 】.", ""]
    by = Counter(x["rule_id"] for x in alerts)
    for rule in by:
        md += [f"## {rule} ({by[rule]})", "", "| " + " | ".join(COLS) + " |", "|" + "---|" * len(COLS)]
        md += ["| " + " | ".join(md_cell(x[c]) for c in COLS) + " |" for x in alerts if x["rule_id"] == rule] + [""]
    (out / f"eval_human_review{tag}.md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "upgraded_text_alerts"}, ensure_ascii=False, indent=1))
    print("error cần chấm:", len(alerts), "| không tính diag.length:", len(alerts) - by["diag.length"])

if __name__ == "__main__":
    main()
