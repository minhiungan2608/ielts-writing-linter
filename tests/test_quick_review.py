import csv
import importlib.util
import io
import os
import select
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/quick_review.py"
spec = importlib.util.spec_from_file_location("quick_review", SCRIPT)
qr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qr)
COLS = ["alert_id", "doc_id", "rule_id", "sentence_context", "matched_text", "suggestion", "suggestions", "explanation_vi", "verdict"]


@pytest.fixture
def sheet(tmp_path):
    p = tmp_path / "r.csv"
    rows = [[f"E{n}", "D", "lex.x", f"Câu số {n}, có 【dấu】 \"nháy\"", "dấu", "", "a / b", "Giải thích.", ""] for n in range(4)]
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([COLS, *rows])
    return p


def press(path, keys, **kw):
    it = iter(keys)
    out = io.StringIO()
    rows = qr.review(path, key=lambda: next(it), out=out, **kw)
    return [r["verdict"] for r in rows], out.getvalue()


def test_keys_save_and_resume(sheet):
    before = qr.load(sheet)[0]
    assert press(sheet, "1sq")[0] == ["TP", "", "", ""]
    assert press(sheet, "x23b1q")[0] == ["TP", "FP", "TP", ""]
    assert press(sheet, "3")[0] == ["TP", "FP", "TP", "DEBATABLE"]
    after = qr.load(sheet)[0]
    assert [{**r, "verdict": ""} for r in after] == before
    assert sheet.read_bytes().startswith(b"\xef\xbb\xbf") and len(list(sheet.parent.iterdir())) == 1


def test_context_is_highlighted(sheet):
    out = press(sheet, "q")[1]
    assert f"{qr.HIT}dấu{qr.OFF}" in out and "【" not in out and "a / b" in out


@pytest.mark.skipif(sys.platform == "win32", reason="cần pty")
def test_real_terminal_single_keypress(sheet):
    import pty
    master, slave = pty.openpty()
    p = subprocess.Popen([sys.executable, str(SCRIPT), str(sheet)], stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    for k in (b"2", b"1", b"q"):  # không có Enter
        seen = b""
        while "lưu & thoát".encode() not in seen:
            assert select.select([master], [], [], 10)[0], "terminal không phản hồi"
            chunk = os.read(master, 4096)
            assert chunk, "tiến trình thoát sớm"
            seen += chunk
        os.write(master, k)
    while select.select([master], [], [], 1)[0]:  # đọc hết để tiến trình con không bị nghẽn
        try:
            if not os.read(master, 4096):
                break
        except OSError:
            break
    assert p.wait(10) == 0
    os.close(master)
    assert [r["verdict"] for r in qr.load(sheet)[0]] == ["FP", "TP", "", ""]
