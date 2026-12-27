"""Khảo sát tiền trạm cho v0.2 (kiểu GECToR). CHỈ đọc dev, không train gì.

Mỗi edit của giáo viên -> ERRANT tách từng token -> nhãn thao tác. Độ phủ đo trên bài CHƯA thấy (5-fold theo bài).
"""
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zlib import crc32
ROOT = Path(__file__).resolve().parents[1]
SIZES = (200, 500, 1000, 2000, 5000)
DET = set("a an the this that these those some any each every another".split())
PREP = set("in on at of for to from by with about into over between among during through within across against under towards toward".split())
VERB = {"VB", "VBD", "VBG", "VBN", "VBP", "VBZ"}

def token_tags(o, c, m):
    """Nhãn cho một thao tác đã tách tới từng token; mỗi nhãn kèm nhóm ngôn ngữ."""
    a, b = o[m.o_start:m.o_end], c[m.c_start:m.c_end]
    fam = family(m.type, a, b)
    if not len(a):
        return [(f"$APPEND_{t.text}", fam) for t in b]
    if not len(b):
        return [("$DELETE", fam)] * len(a)
    if len(a) == len(b) == 1:
        x, y = a[0], b[0]
        if x.text != y.text and x.lower_ == y.lower_:
            return [("$TRANSFORM_CASE_" + ("CAPITAL" if y.text.istitle() else "LOWER" if y.is_lower else "UPPER"), fam)]
        if x.lemma_.lower() == y.lemma_.lower() or m.type.startswith(("R:NOUN:NUM", "R:VERB:SVA", "R:VERB:FORM", "R:VERB:TENSE", "R:VERB:INFL")):
            if {x.tag_, y.tag_} == {"NN", "NNS"}:
                return [("$TRANSFORM_AGREEMENT_" + ("PLURAL" if y.tag_ == "NNS" else "SINGULAR"), fam)]
            if x.tag_ in VERB and y.tag_ in VERB and x.tag_ != y.tag_ and x.lemma_.lower() == y.lemma_.lower():
                return [(f"$TRANSFORM_VERB_{x.tag_}_{y.tag_}", fam)]
        return [(f"$REPLACE_{y.text}", fam)]
    # ORTH nhiều token: gộp/tách
    if "".join(t.text for t in a).replace("-", "") == "".join(t.text for t in b).replace("-", ""):
        return [("$MERGE" if len(a) > len(b) else "$TRANSFORM_SPLIT", fam)]
    out = [(f"$REPLACE_{y.text}", fam) for _, y in zip(a, b)]
    return out + [("$DELETE", fam)] * (len(a) - len(b)) + [(f"$APPEND_{t.text}", fam) for t in b[len(a):]]

def family(typ, a, b):
    ws = {t.lower_ for t in a} | {t.lower_ for t in b}
    if ws and ws <= DET: return "mạo từ / từ hạn định"
    if ws and ws <= PREP: return "giới từ"
    t = typ[2:]
    if t in ("VERB:TENSE", "VERB:FORM", "VERB:SVA", "VERB:INFL"): return "chia động từ"
    if t in ("NOUN:NUM", "NOUN:INFL", "NOUN:POSS"): return "số nhiều / sở hữu"
    if t == "MORPH": return "từ loại"
    if t == "SPELL": return "chính tả"
    if t in ("ORTH", "PUNCT"): return "dấu câu / viết hoa"
    if t == "WO": return "trật tự từ"
    return "chọn từ / diễn đạt"

def work(rows):
    import errant, spacy
    nlp = spacy.load("en_core_web_sm", disable=["ner"]); ann = errant.load("en", nlp)
    docs = nlp.pipe([x for r in rows for x in (r["o"], r["c"])], batch_size=128)
    out = []
    for r, o, c in zip(rows, docs, docs):
        edits = ann.annotate(o, c, merging="all-split")
        tags = [t for m in edits for t in token_tags(o, c, m)]
        changed = sum(max(m.o_end - m.o_start, m.c_end - m.c_start) for m in edits)
        spans = []
        if r["span"][0] >= 0:
            for m in edits:
                if m.o_end > m.o_start:
                    s = (o[m.o_start].idx, o[m.o_end - 1].idx + len(o[m.o_end - 1]))
                else:  # chèn: tính hai token kề
                    k = max(0, m.o_start - 1); e = min(len(o) - 1, m.o_start)
                    s = (o[k].idx, o[e].idx + len(o[e]))
                spans.append((r["span"][0] + s[0], r["span"][0] + s[1], family(m.type, o[m.o_start:m.o_end], c[m.c_start:m.c_end])))
        out.append({"doc": r["doc"], "n_o": len(o), "n_c": len(c), "changed": changed, "tags": tags, "spans": spans})
    return out

def curve(rows):
    """Độ phủ ngoài mẫu: từ điển nhãn lấy từ 4/5 số bài, đo trên 1/5 còn lại."""
    fold = lambda r: crc32(r["doc"].encode()) % 5
    acc = {k: Counter() for k in SIZES}
    for f in range(5):
        vocab = [t for t, _ in Counter(t for r in rows if fold(r) != f for t, _ in r["tags"]).most_common()]
        for k in SIZES:
            top = set(vocab[:k])
            for r in rows:
                if fold(r) == f:
                    hit = [t in top for t, _ in r["tags"]]
                    acc[k].update(ops=len(hit), ops_in=sum(hit), edits=1, edits_in=all(hit))
            acc[k]["vocab"] += min(k, len(vocab)) / 5
    allc = Counter(t for r in rows for t, _ in r["tags"]); n = sum(allc.values())
    return {f"top_{k}": {"tag_coverage_heldout": round(a["ops_in"] / a["ops"], 4), "full_edit_coverage_heldout": round(a["edits_in"] / a["edits"], 4),
                         "tag_coverage_in_sample": round(sum(x for _, x in allc.most_common(k)) / n, 4), "avg_vocab_used": round(a["vocab"])} for k, a in acc.items()}

def kind(t):
    return "_".join(t.split("_")[:2]) if t.startswith("$TRANSFORM") else t.split("_")[0]

if __name__ == "__main__":
    src = [json.loads(l) for l in open(ROOT / "work/micro_dev.jsonl", encoding="utf-8")]
    dev = {r["doc_id"] for r in map(json.loads, open(ROOT / "corpus/annotated_edits_v1.jsonl", encoding="utf-8")) if r["split"] == "dev"}
    assert {r["doc"] for r in src} <= dev
    with ProcessPoolExecutor(6) as ex:
        rows = [x for part in ex.map(work, [src[i::18] for i in range(18)]) for x in part]
    rows = [r for r in rows if r["tags"]]
    # "sửa sát": đổi ít token và phần lớn câu giữ nguyên
    micro = [r for r in rows if r["n_o"] <= 40 and r["changed"] <= 5 and r["changed"] / max(r["n_o"], r["n_c"]) <= .34]
    tight = [r for r in micro if r["changed"] <= 2]
    hits = defaultdict(list); split = json.load(open(ROOT / "reports/browser_split.json", encoding="utf-8"))["rules"]
    for h in json.load(open(ROOT / "work/hits_engine_dev.json", encoding="utf-8")):
        if h["src"] == "essay" and h["severity"] != "info" and h["end_char"] and h["end_char"] - h["start_char"] < 60:
            hits[h["doc_id"]].append((h["start_char"], h["end_char"], split[h["rule_id"]]["group"][0]))
    rec = defaultdict(Counter)
    for r in micro:
        for a, b, fam in r["spans"]:
            g = {x[2] for x in hits[r["doc"]] if x[0] < b and a < x[1]}
            for k in (fam, "TẤT CẢ"):
                rec[k].update(n=1, any=bool(g), browser="A" in g)
    def stats(rs):
        ops = [t for r in rs for t in r["tags"]]; n = len(ops); c = Counter(t for t, _ in ops)
        return {"edits": len(rs), "essays": len({r["doc"] for r in rs}), "token_ops": n, "distinct_tags": len(c), "tags_seen_once": sum(v == 1 for v in c.values()),
                "by_operation": {k: {"n": v, "share": round(v / n, 4)} for k, v in Counter(kind(t) for t, _ in ops).most_common()},
                "by_language_family": {k: {"n": v, "share": round(v / n, 4)} for k, v in Counter(f for _, f in ops).most_common()},
                "coverage": curve(rs), "top_40_tags": c.most_common(40)}
    out = {"split": "dev", "method": "ERRANT all-split; coverage đo 5-fold theo bài; micro: <=40 token, đổi <=5 token và <=34% câu; tight: đổi <=2 token",
           "all_teacher_edits": len(rows), "micro_share": round(len(micro) / len(rows), 4), "tight_share": round(len(tight) / len(rows), 4),
           "micro": stats(micro), "tight": stats(tight),
           "v011_overlap_with_micro_ops": {k: {"ops": c["n"], "touched_by_error_or_warn": round(c["any"] / c["n"], 4), "touched_by_browser_rules": round(c["browser"] / c["n"], 4)} for k, c in sorted(rec.items(), key=lambda x: -x[1]["n"])}}
    (ROOT / "reports/v02_gector_feasibility.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
