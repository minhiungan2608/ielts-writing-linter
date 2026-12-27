"""Chấm tay nhanh trong terminal, lưu sau mỗi phím.

    python scripts/quick_review.py [reports/eval_human_review_v011.csv]

1 = TP   2 = FP   3 = DEBATABLE   s = bỏ qua   b = quay lại ca trước   q = lưu và thoát
Mở lại thì tiếp tục ở ca chưa chấm. Thêm --all để xem lại cả ca đã chấm.
"""
import argparse, csv, os, shutil, sys, tempfile, textwrap
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "reports/eval_human_review_v011.csv"
KEYS = {"1": "TP", "2": "FP", "3": "DEBATABLE"}
COLOR = {"TP": "\033[32m", "FP": "\033[31m", "DEBATABLE": "\033[33m"}
BOLD, DIM, HIT, OFF = "\033[1m", "\033[2m", "\033[1;97;41m", "\033[0m"

def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        rows, cols = list(r), r.fieldnames or []
    if not rows or not {"alert_id", "rule_id", "sentence_context", "verdict"} <= set(cols):
        raise ValueError("file không đúng định dạng chấm tay")
    return rows, cols

def save(path, rows, cols):
    """Ghi ra file tạm rồi đổi tên, để mất điện giữa chừng cũng không hỏng file."""
    fd, tmp = tempfile.mkstemp(dir=Path(path).parent, suffix=".tmp")
    try:
        with open(fd, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
        shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True); raise

def read_key():
    return sys.stdin.read(1) or "q"

@contextmanager
def single_key_mode():
    """Đọc từng phím không cần Enter. Bật một lần cho cả phiên để bấm nhanh không bị rơi phím."""
    if not sys.stdin.isatty():
        yield; return
    import termios, tty
    fd = sys.stdin.fileno(); old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSANOW); yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

def card(row, pos, total, done):
    width = min(shutil.get_terminal_size((96, 30)).columns, 100) - 4
    wrap = lambda s: "\n".join("  " + x for x in textwrap.wrap(s, width) or [""])
    # tô màu sau khi ngắt dòng; bật lại màu ở đầu dòng nếu chỗ bị bắt dài hơn một dòng
    text, lines, on = wrap(row["sentence_context"]), [], False
    for line in text.split("\n"):
        out = line[:2] + (HIT if on else "")
        for c in line[2:]:
            if c == "【": on = True; out += HIT
            elif c == "】": on = False; out += OFF
            else: out += c
        lines.append(out + (OFF if on else ""))
    fix = f"{COLOR['TP']}{row.get('suggestion')}{OFF}" if row.get("suggestion") else f"{DIM}chọn một:{OFF} {row['suggestions']}" if row.get("suggestions") else f"{DIM}không có{OFF}"
    old = f"   đã chấm: {COLOR.get(row['verdict'], '')}{row['verdict']}{OFF}" if row["verdict"] else ""
    return (f"{BOLD}Ca {pos}/{total}{OFF}  {DIM}{row['alert_id']}  {row['rule_id']}  đã chấm {done}/{total}{OFF}{old}\n\n" + "\n".join(lines) +
            f"\n\n  {BOLD}Gợi ý:{OFF} {fix}\n{wrap(row.get('explanation_vi') or '')}\n\n"
            f"  {COLOR['TP']}1{OFF} TP   {COLOR['FP']}2{OFF} FP   {COLOR['DEBATABLE']}3{OFF} DEBATABLE   {DIM}s bỏ qua   b quay lại   q lưu & thoát{OFF}\n")

def review(path, everything=False, key=read_key, out=sys.stdout):
    rows, cols = load(path)
    queue = [i for i, r in enumerate(rows) if everything or not (r["verdict"] or "").strip()]
    n = 0
    while n < len(queue):
        row = rows[queue[n]]
        clear = "\033[2J\033[H" if out.isatty() else ""
        out.write(clear + card(row, queue[n] + 1, len(rows), sum(bool(r["verdict"]) for r in rows))); out.flush()
        k = key().lower()
        if k in KEYS:
            row["verdict"] = KEYS[k]; save(path, rows, cols); n += 1
        elif k == "s": n += 1
        elif k == "b": n = max(0, n - 1)
        elif k in ("q", "\x03", "\x04"): break
    c = Counter(r["verdict"] or "chưa chấm" for r in rows)
    out.write("\nĐã lưu. " + ", ".join(f"{k}: {v}" for k, v in c.items()) + "\n")
    lang = [r["verdict"] for r in rows if r["rule_id"] != "diag.length" and r["verdict"]]
    if lang:
        out.write(f"Full-Quality Precision (bỏ đếm độ dài, {len(lang)} ca đã chấm): {lang.count('TP') / len(lang):.1%}\n")
    if c["chưa chấm"]:
        out.write("Chạy lại lệnh cũ để chấm tiếp.\n")
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Chấm tay nhanh"); ap.add_argument("csv", nargs="?", default=DEFAULT); ap.add_argument("--all", action="store_true", help="xem lại cả ca đã chấm")
    a = ap.parse_args()
    try:
        with single_key_mode():
            review(a.csv, a.all)
    except KeyboardInterrupt:
        print("\nĐã thoát. Các ca đã chấm đều được lưu.")
    except (OSError, ValueError) as e:
        sys.exit(f"Lỗi: {e}")
