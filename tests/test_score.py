import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import score_human_review as s  # noqa: E402


def write(p, rows, delim=",", enc="utf-8-sig"):
    with open(p, "w", newline="", encoding=enc) as f:
        w = csv.writer(f, delimiter=delim)
        w.writerow(["alert_id", "rule_id", "sentence_context", "verdict"])
        w.writerows([f"E{i}", r, "a, b; c\nd", v] for i, (r, v) in enumerate(rows))
    return p


@pytest.mark.parametrize("delim", [",", ";"])
def test_scores_and_flags(tmp_path, capsys, delim):
    p = write(tmp_path / "r.csv", [("good", "TP")] * 19 + [("good", "fp ")] + [("bad", "TP")] * 8 + [("bad", "FP")] * 2 + [("bad", "DEBATABLE"), ("new", "")], delim)
    t = s.summarize(s.load(p))
    assert (t["tp"], t["fp"], t["debatable"], t["unrated"]) == (27, 3, 1, 1)
    assert t["precision"] == 0.9 and t["strict"] == pytest.approx(27 / 31)
    assert s.main([str(p)]) == 0
    out = capsys.readouterr().out
    assert "Rule dưới 90%: bad\n" in out and "Chưa chấm 1/32" in out


def test_invalid_verdict(tmp_path):
    assert s.main([str(write(tmp_path / "r.csv", [("a", "yes")]))]) == 2


def test_wilson():
    lo, hi = s.wilson(66, 67)
    assert 0.91 < lo < 0.93 and hi > 0.99
