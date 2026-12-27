"""Độ bền: offset, chồng lấn, xác định, schema. Mọi văn bản đều tự viết."""
import json
import re
from pathlib import Path

import pytest

import linter
from linter import Linter, lint_essay
from linter.cli import main
from linter.engine import resolve_overlaps

SCHEMA = json.loads((Path(linter.__file__).parent / "schema.json").read_text(encoding="utf-8"))
PARA = ("The goverment’s plan — which was “bold” – cost $1.5m in the 1990s, and it rised by 45.6%. Many kids suffers alot , however they "
        "is happy. A 20-year-old  student said it  was a important step.\r\n\r\nWhereas the figure reached to 20 millions. ")
EDGE = {
    "curly": "It’s “cheap” and the city’s ‘old’ goverment don’t agree.",
    "dashes": "The plan—an useful one—was slow – very slow – and it have limits.",
    "crlf": "Prices rised.\r\nThis are bad.\r\n\r\nIn term of cost,it is a important issue.\r\n",
    "lone_cr": "Prices rised.\rThis are bad.",
    "spaces": "The    goverment   have    a   important    role  .   It   are   slow .",
    "tabs_nbsp": "The\tgoverment\u00a0acts , and\u2009it have a\u00a0important role.",
    "zero_width": "The gover\u200bment acts. It\ufeff have limits.",
    "empty": "", "blank": " \r\n\t ", "digits": "1990 2000 45.6 1,200 3", "punct": "?!… — – “” ’ ;;; ,,, ...",
    "task1": "Sales hit $1.5m, up 45.6% on the 1990s; a 20-year-old paid £3.20–£4 (≈5%), i.e. 1,200 units/yr vs. 12.300 in Q4.",
    "emoji": "😀 The goverment 👩‍👩‍👧 acts. i agree 😀 with it’s plan.",
    "combining": "The cafe\u0301 have a important goverment role.",
    "cjk": "政府 goverment 说 it have limits。",
    "long_token": "a" * 5000 + " goverment",
    "no_stop": "however " * 300,
    "nested": "Whereas the prices rised to 20 millions in the goverment sector. However it are slow, however i agree.",
    "long": PARA * 78,
}


def validate(value, schema):
    """Bộ kiểm JSON Schema tối giản cho đúng các từ khóa schema.json dùng."""
    known = {"$schema", "$defs", "$ref", "title", "description", "type", "enum", "pattern", "properties", "required",
             "additionalProperties", "items", "minimum", "maxItems", "minLength", "uniqueItems"}
    assert set(schema) <= known
    if "$ref" in schema:
        return validate(value, SCHEMA["$defs"][schema["$ref"].rsplit("/", 1)[1]])
    if "enum" in schema:
        assert value in schema["enum"]
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        name = {bool: "boolean", int: "integer", float: "number", str: "string", list: "array", dict: "object", type(None): "null"}[type(value)]
        assert name in types or name == "integer" and "number" in types, (value, types)
    if isinstance(value, dict):
        assert set(schema.get("required", ())) <= set(value)
        if schema.get("additionalProperties") is False:
            assert set(value) <= set(schema["properties"])
        for k, v in value.items():
            validate(v, schema.get("properties", {}).get(k, {}))
    elif isinstance(value, list):
        assert len(value) <= schema.get("maxItems", len(value))
        assert not schema.get("uniqueItems") or len(set(value)) == len(value)
        for v in value:
            validate(v, schema.get("items", {}))
    elif isinstance(value, str):
        assert len(value) >= schema.get("minLength", 0) and re.search(schema.get("pattern", ""), value)
    elif isinstance(value, (int, float)) and "minimum" in schema:
        assert value >= schema["minimum"]


def check(text, result):
    validate(result, SCHEMA)
    end = 0
    for i in result["issues"]:
        a, b = i["start_char"], i["end_char"]
        assert 0 <= a <= b <= len(text) and text[a:b] == i["matched_text"]
        if a == b:
            assert a == 0 and i["matched_text"] == ""
            continue
        assert a >= end, f"chồng lấn: {i}"
        end = b


@pytest.mark.parametrize("task", ["TASK_1", "TASK_2"])
@pytest.mark.parametrize("name", EDGE)
def test_edge_text_invariants(name, task):
    check(EDGE[name], lint_essay(EDGE[name], task))


def test_long_essay_really_is_3000_words():
    r = lint_essay(EDGE["long"])
    assert r["diagnostics"]["word_count"] >= 3000
    assert {"lex.spelling", "lex.irregular-past", "lex.a-an"} <= {i["rule_id"] for i in r["issues"]}


@pytest.mark.parametrize("name", ["empty", "blank", "digits", "punct"])
def test_no_language_no_language_errors(name):
    assert not [i for i in lint_essay(EDGE[name])["issues"] if i["end_char"]]


def test_task1_figures_are_not_flagged():
    assert not [i for i in lint_essay(EDGE["task1"], "TASK_1")["issues"] if i["severity"] == "error" and i["end_char"]]


@pytest.mark.parametrize("name", ["curly", "crlf", "emoji", "nested", "long"])
def test_byte_identical_output(name):
    def run(f):
        return json.dumps(f(EDGE[name]), ensure_ascii=False).encode()
    first = run(lint_essay)
    assert all(run(lint_essay) == first for _ in range(3))
    lint_essay("Something else entirely, however it differ.")
    assert run(lint_essay) == first
    if name == "nested":
        assert run(Linter().lint) == first


def test_applying_every_auto_fix_keeps_text_consistent():
    text = EDGE["nested"]
    for i in reversed(lint_essay(text)["issues"]):
        if i["auto_fix"]:
            text = text[:i["start_char"]] + i["suggestion"] + text[i["end_char"]:]
    assert "rose" in text and "20 million " in text and "government" in text
    check(text, lint_essay(text))


# ---------- quy tắc xử lý xung đột ----------
def issue(rule, a, b, severity="error", fix="x"):
    return {"rule_id": rule, "start_char": a, "end_char": b, "severity": severity, "suggestion": fix}


@pytest.mark.parametrize("issues,kept", [
    ([issue("a", 0, 5, "warn"), issue("b", 3, 9)], {"b"}),                      # nặng hơn thắng
    ([issue("a", 0, 5, fix=None), issue("b", 3, 30)], {"b"}),                   # có gợi ý thắng, dù dài hơn
    ([issue("a", 0, 30), issue("b", 3, 9)], {"b"}),                             # ngắn hơn thắng
    ([issue("a", 0, 5), issue("b", 4, 9)], {"a"}),                              # hòa: đứng trước
    ([issue("b", 0, 5), issue("a", 0, 5)], {"a"}),                              # trùng khít: theo rule_id
    ([issue("a", 0, 5), issue("b", 5, 9)], {"a", "b"}),                         # kề nhau không phải chồng lấn
    ([issue("s", 0, 50, fix=None), issue("a", 3, 9), issue("b", 20, 25)], {"a", "b"}),
    ([issue("a", 0, 4), issue("m", 3, 8, "warn"), issue("b", 7, 9)], {"a", "b"}),
    ([issue("d", 0, 0, "warn", None), issue("a", 0, 5), issue("d", 0, 0, "warn", None)], {"d", "a"}),
])
def test_overlap_priority(issues, kept):
    for order in (issues, issues[::-1]):
        out = resolve_overlaps(order)
        assert {i["rule_id"] for i in out} == kept and len(out) == len(kept)


@pytest.mark.parametrize("args", [["--format", "json"], ["--json"], ["--format", "text"], []])
def test_cli_formats(tmp_path, capsys, args):
    p = tmp_path / "e.txt"
    p.write_text("The goverment acts. Prices are rasing.", encoding="utf-8")
    assert main([str(p), *args]) == 1
    out = capsys.readouterr()
    assert out.err == ""
    if args and args[-1] != "text":
        validate(json.loads(out.out), SCHEMA)
    else:
        assert "'government'" in out.out and "raising" in out.out
