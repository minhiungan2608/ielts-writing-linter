"""Bản JS phải khớp từng cảnh báo với bản Python tắt spaCy. Câu dev chỉ được đọc lúc chạy, không ghi vào test."""
import importlib.util
import json
import gzip
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="không có Node")


def script(name):
    spec = importlib.util.spec_from_file_location(name[3:], ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def parity():
    subprocess.run(["node", "build.mjs"], cwd=ROOT / "js", check=True, capture_output=True)
    return script("41_js_parity")


def test_asset_is_up_to_date():
    fresh = json.loads(json.dumps(script("40_build_js_assets").build()))
    assert json.loads(gzip.decompress((ROOT / "js/assets/linter-data.json.gz").read_bytes())) == fresh, "chạy scripts/40_build_js_assets.py"
    count = {s: sum(r["severity"] == s for r in fresh["rules"]) for s in ("error", "warn", "info")}
    assert count == {"error": 46, "warn": 13, "info": 7}


def test_handmade_and_fuzz(parity):
    assert parity.compare(parity.handmade() + parity.fuzz(800, seed=7)) == []


def test_spelling_ranking(parity):
    assert parity.compare(parity.typos(1500, seed=7)) == []


@pytest.mark.skipif(not (ROOT / "corpus").exists(), reason="không có corpus")
def test_dev_sample(parity):
    jobs = parity.dev(300)
    assert len(jobs) >= 300
    assert [(n, d) for n, d in parity.compare(jobs)] == []


def test_comparison_detects_a_difference(parity):
    job = ("😀 The goverment acts.", "TASK_2")
    py, js = parity.python_side([job])[0], parity.js_side([job])[0]
    assert parity.differences(job, py, js) == []
    for change in ({"start_char": 0}, {"suggestions": []}, {"auto_fix": False}, {"severity": "warn"}, {"start_utf16": 5}):
        broken = json.loads(json.dumps(js))
        next(i for i in broken["issues"] if i["rule_id"] == "lex.spelling").update(change)
        assert parity.differences(job, py, broken), change
