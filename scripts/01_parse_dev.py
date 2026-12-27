"""Tách micro-edit bằng ERRANT cho từng edit của tập DEV. Kết quả: work/micro_dev.jsonl
Tập eval bị loại ngay khi đọc file."""
import json, multiprocessing as mp, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def load_dev():
    with open(ROOT/'corpus/annotated_edits_v1.jsonl') as f:
        return [r for r in map(json.loads, f) if r['split'] == 'dev']

def work(chunk):
    import errant, spacy
    nlp = spacy.load('en_core_web_sm', disable=['ner'])
    ann = errant.load('en', nlp)
    keys, texts = [], []
    for r in chunk:
        for i, e in enumerate(r['edits']):
            keys.append((r, i, e)); texts += [e['original'], e['revised']]
    docs = list(nlp.pipe(texts, batch_size=128))
    out = []
    for k, (r, i, e) in enumerate(keys):
        o, c = docs[2*k], docs[2*k+1]
        ms = [[m.type, m.o_str, m.c_str, m.o_start, m.o_end] for m in ann.annotate(o, c)]
        s = r['essay_text'].find(e['original'])
        out.append(dict(doc=r['doc_id'], i=i, task=r['task_type'], band=r['overall_band'], cat=e['category'],
            o=e['original'], c=e['revised'], why=e['explanation_vi'], span=[s, s+len(e['original'])],
            n_o=len(o), n_c=len(c), otok=[t.text for t in o], micro=ms))
    return out

if __name__ == '__main__':
    t = time.time(); D = load_dev(); n = 24
    with mp.Pool(6) as p: res = p.map(work, [D[i::n] for i in range(n)], chunksize=1)
    with open(ROOT/'work/micro_dev.jsonl', 'w') as f:
        for ch in res:
            for x in ch: f.write(json.dumps(x, ensure_ascii=False)+'\n')
    print('edits', sum(map(len, res)), 'sec', round(time.time()-t, 1))
