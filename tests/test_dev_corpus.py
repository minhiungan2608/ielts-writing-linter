"""Bất biến trên toàn bộ dev. Tự bỏ qua khi không có corpus (corpus không nằm trong repo). Không in nội dung bài."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

CORPUS = Path(__file__).resolve().parents[1] / "corpus/annotated_edits_v1.jsonl"


def broken(jobs):
    from linter import Linter
    engine, bad = Linter(), []
    for n, (doc, task, text) in enumerate(jobs):
        result = engine.lint(text, task)
        end = 0
        for i in result["issues"]:
            a, b = i["start_char"], i["end_char"]
            if not 0 <= a <= b <= len(text) or text[a:b] != i["matched_text"]:
                bad.append((doc, i["rule_id"], "offset"))
            if b > a:
                if a < end:
                    bad.append((doc, i["rule_id"], "overlap"))
                end = b
        if n % 4 == 0 and json.dumps(engine.lint(text, task)) != json.dumps(result):
            bad.append((doc, "", "nondeterministic"))
    return bad


@pytest.mark.skipif(not CORPUS.exists(), reason="không có corpus")
def test_dev_offsets_overlaps_determinism():
    with open(CORPUS, encoding="utf-8") as f:
        rows = [r for r in map(json.loads, f) if r["split"] == "dev"]
    jobs = [(r["doc_id"], r["task_type"], r[k]) for r in rows for k in ("essay_text", "upgraded_text") if r[k]]
    assert len(jobs) > 4000
    with ProcessPoolExecutor(6) as pool:
        assert [x for part in pool.map(broken, [jobs[i::12] for i in range(12)]) for x in part] == []
