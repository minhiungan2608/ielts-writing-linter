import json
import re

import pytest

from linter import Linter, lint_essay
from linter.cli import main
from linter.diagnostics import compute, sentence_spans
from linter.engine import BANK_PATH
from linter.suggest import FUNCS

BANK = json.loads(BANK_PATH.read_text(encoding="utf-8"))
KEYS = {"rule_id", "tier", "severity", "start_char", "end_char", "matched_text", "suggestion", "suggestions", "auto_fix", "explanation_vi"}
MESSY = "In term of cost,many kids suffers alot .\r\n\r\nThe goverment is slow, however it’s cheap. 😀 i can’t agree  ,however they do."


def test_output_schema_and_offsets():
    r = lint_essay(MESSY)
    assert r["issues"] and json.loads(json.dumps(r)) == r
    for i in r["issues"]:
        assert set(i) == KEYS
        assert MESSY[i["start_char"]:i["end_char"]] == i["matched_text"]
        assert i["suggestion"] is None or i["suggestion"] != i["matched_text"]
        assert len(i["suggestions"]) <= 5 and len(set(i["suggestions"])) == len(i["suggestions"])
        assert i["suggestion"] is None or i["suggestions"][0] == i["suggestion"]
        assert i["auto_fix"] is (i["suggestion"] is not None and i["severity"] == "error")
    assert [i["start_char"] for i in r["issues"]] == sorted(i["start_char"] for i in r["issues"])


@pytest.mark.parametrize("text", ["", "   \n\n ", "?!", "Word", "Hello 世界 😀", "a\r\nb", "However", "to", "one of the"])
def test_degenerate_input(text):
    for task in ("TASK_1", "TASK_2"):
        assert lint_essay(text, task)["diagnostics"]["below_min_words"]


def test_bad_arguments():
    with pytest.raises(ValueError):
        lint_essay("Hello.", "TASK_3")
    with pytest.raises(TypeError):
        lint_essay(None)


def test_deterministic():
    assert lint_essay(MESSY) == lint_essay(MESSY)


def test_bank_is_well_formed():
    assert len(BANK["rules"]) == 79
    for r in BANK["rules"]:
        assert r["examples"] and r["explanation_vi"].endswith(".")
        # lời giải thích dành cho người học: không lẫn ghi chú nội bộ
        assert not re.search(r"\b(?:rule|regex|dev|eval|precision|matcher|band|LLM|TODO|note)\b|quy tắc nội bộ", r["explanation_vi"], re.I)
        assert "fn" not in r.get("suggest", {}) or r["suggest"]["fn"] in FUNCS


def test_every_map_entry_is_reachable():
    """Mỗi khóa trong bảng gợi ý phải được chính pattern của rule đó bắt trọn."""
    for r in BANK["rules"]:
        for key in r.get("suggest", {}).get("map", {}):
            # một số pattern có lookahead/lookbehind nên cần ngữ cảnh hai bên
            matches = [m for head in ("", ", ", ". ") for tail in ("", " 50%", " the last", ", ")
                       for m in re.finditer(r["matcher"]["pattern"], head + key + tail, re.I)]
            assert any(m[0].lower() == key for m in matches), (r["rule_id"], key)


def test_disabled_rule_does_not_fire(tmp_path):
    bank = dict(BANK, rules=[r for r in BANK["rules"] if r["rule_id"] != "lex.spelling"])
    p = tmp_path / "b.json"
    p.write_text(json.dumps(bank), encoding="utf-8")
    assert all(i["rule_id"] != "lex.spelling" for i in Linter(p).lint("The goverment acts.")["issues"])


def test_diagnostics():
    d = compute("Costs rose by 3.5% in 2010. However, well-known firms, e.g. Apple, didn't care.\n\nIn addition, 1,200 left.", "TASK_1")
    assert (d["word_count"], d["paragraph_count"], d["sentence_count"]) == (18, 2, 3)
    assert d["avg_sentence_length"] == 6.0
    assert d["opening_linker_ratio"] == pytest.approx(0.667)


def test_sentence_spans_cover_text_slices():
    t = "First one. Second one!\nThird line without stop"
    assert [t[a:b] for a, b in sentence_spans(t)] == ["First one.", "Second one!", "Third line without stop"]


@pytest.mark.parametrize("task,n,short", [("TASK_1", 149, True), ("TASK_1", 150, False), ("TASK_2", 249, True), ("TASK_2", 250, False)])
def test_length_boundary(task, n, short):
    assert ("diag.length" in {i["rule_id"] for i in lint_essay("word " * n, task)["issues"]}) is short


def test_cli(tmp_path, capsys):
    p = tmp_path / "e.txt"
    p.write_text("The goverment acts.", encoding="utf-8")
    assert main([str(p), "--task", "1", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["task_type"] == "TASK_1"
    assert main([str(p)]) == 1
    assert "government" in capsys.readouterr().out
    p.write_text("People value clean cities. " * 70, encoding="utf-8")
    assert main([str(p), "--min-severity", "error"]) == 0
    assert main([str(tmp_path / "missing.txt")]) == 2
