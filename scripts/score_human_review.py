"""Tổng hợp precision từ file chấm tay.

    python scripts/score_human_review.py [reports/eval_human_review.csv] [--threshold 0.9]

Precision = TP / (TP + FP). DEBATABLE được tách riêng; cột "chặt" tính DEBATABLE là FP.
"""
import argparse, csv, io, sys
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path

VERDICTS = ("TP", "FP", "DEBATABLE")
DEFAULT = Path(__file__).resolve().parents[1] / "reports/eval_human_review.csv"

def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, m - h), min(1.0, m + h)

def load(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    header = text.split("\n", 1)[0]
    rows = list(csv.DictReader(io.StringIO(text), delimiter=max(",;\t", key=header.count)))  # Excel có thể lưu bằng ;
    if not rows or not {"alert_id", "rule_id", "verdict"} <= set(rows[0]):
        raise ValueError("Thiếu cột alert_id, rule_id hoặc verdict")
    bad = []
    for r in rows:
        r["verdict"] = (r["verdict"] or "").strip().upper()
        if r["verdict"] and r["verdict"] not in VERDICTS:
            bad.append(f"{r['alert_id']}={r['verdict']}")
    if bad:
        raise ValueError("Verdict không hợp lệ (chỉ nhận TP/FP/DEBATABLE): " + ", ".join(bad))
    return rows

def summarize(rows):
    c = Counter(r["verdict"] for r in rows)
    tp, fp, db = (c[v] for v in VERDICTS)
    return {"tp": tp, "fp": fp, "debatable": db, "unrated": c[""], "precision": tp / (tp + fp) if tp + fp else None,
            "strict": tp / (tp + fp + db) if tp + fp + db else None, "ci": wilson(tp, tp + fp)}

def below(s, threshold):
    return s["precision"] is not None and s["precision"] < threshold

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("csv", nargs="?", default=DEFAULT); ap.add_argument("--threshold", type=float, default=0.9)
    a = ap.parse_args(argv)
    try:
        rows = load(a.csv)
    except (OSError, ValueError) as e:
        print(f"Lỗi: {e}", file=sys.stderr); return 2
    f = lambda x: "   -  " if x is None else f"{x:6.1%}"
    def line(name, s, mark=""):
        ci = f"[{s['ci'][0]:.0%}; {s['ci'][1]:.0%}]" if s["precision"] is not None else "-"
        print(f"{name:26}{s['tp']:4}{s['fp']:4}{s['debatable']:5}{s['unrated']:7}   {f(s['precision'])}  {ci:13}{f(s['strict'])}  {mark}")
    groups = defaultdict(list)
    for r in rows:
        groups[r["rule_id"]].append(r)
    stats = {k: summarize(v) for k, v in groups.items()}
    print(f"{'':26}{'TP':>4}{'FP':>4}{'DEB':>5}{'chưa':>7}   precision  CI 95%      chặt")
    line("TỔNG", summarize(rows))
    line("TỔNG trừ diag.length", summarize([r for r in rows if r["rule_id"] != "diag.length"]))
    print()
    flagged = []
    for k in sorted(stats, key=lambda k: (stats[k]["precision"] is None, stats[k]["precision"] or 0, k)):
        s = stats[k]; n = s["tp"] + s["fp"]
        mark = ""
        if below(s, a.threshold):
            flagged.append(k); mark = "<< DƯỚI NGƯỠNG" + (" (mẫu nhỏ)" if n < 10 else "")
        line(k, s, mark)
    left = sum(not r["verdict"] for r in rows)
    if left:
        print(f"\nChưa chấm {left}/{len(rows)} cảnh báo, kết quả trên mới là tạm thời.")
    print(f"\nRule dưới {a.threshold:.0%}: " + (", ".join(flagged) or ("chưa kết luận được" if left == len(rows) else "không có")))
    return 0

if __name__ == "__main__":
    sys.exit(main())
