"""Chạy engine hiện tại trên dev: bài học viên và upgraded_text (đối chứng sạch). KHÔNG đụng eval."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
def work(chunk):
    from linter import Linter
    L = Linter(); out = []
    for doc, task, src, text in chunk:
        for i in L.lint(text, task)["issues"]:
            a, b = i["start_char"], i["end_char"]
            out.append({"doc_id": doc, "src": src, "ctx": text[max(0, a-90):a] + "[[" + text[a:b] + "]]" + text[b:b+70], **i})
    return out
if __name__ == "__main__":
    rows = [r for r in map(json.loads, open(ROOT/"corpus/annotated_edits_v1.jsonl", encoding="utf-8")) if r["split"] == "dev"]
    jobs = [(r["doc_id"], r["task_type"], s, r[k]) for r in rows for s, k in (("essay", "essay_text"), ("clean", "upgraded_text")) if r[k]]
    with ProcessPoolExecutor(6) as ex:
        hits = [h for part in ex.map(work, [jobs[i::12] for i in range(12)]) for h in part]
    json.dump(hits, open(ROOT/"work/hits_engine_dev.json", "w"), ensure_ascii=False)
    print(len(jobs), "văn bản,", len(hits), "cảnh báo")
