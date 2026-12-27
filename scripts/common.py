import json, re, math, collections as C
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
def load_essays(split='dev'):
    with open(ROOT/'corpus/annotated_edits_v1.jsonl') as f:
        return {r['doc_id']: r for r in map(json.loads, f) if r['split'] == split}
def load_micro():
    with open(ROOT/'work/micro_dev.jsonl') as f: return [json.loads(l) for l in f]
W = re.compile(r"[a-z]+(?:[’'-][a-z]+)*")
def words(s): return W.findall(s.lower())
QUOTE = re.compile(r"(?<![A-Za-z])['\"‘“]([A-Za-z][^'\"‘“”]{0,60}(?:['’][a-z][^'\"‘“”]{0,40})?)['\"’”](?![A-Za-z])")
def quotes(why): return [q.strip(' .,').lower() for q in QUOTE.findall(why)]
def topic_clusters(docs, thr=0.30):
    """Corpus không có trường đề bài -> gom bài cùng đề bằng TF-IDF (leader clustering)."""
    ids = list(docs); bags = [C.Counter(w for w in words(docs[d]['essay_text']) if len(w) > 3) for d in ids]
    df = C.Counter(w for b in bags for w in b); n = len(ids)
    vocab = {w: i for i, w in enumerate(w for w, c in df.items() if 3 <= c <= .2*n)}
    X = np.zeros((n, len(vocab)), 'f4')
    for i, b in enumerate(bags):
        for w, c in b.items():
            if w in vocab: X[i, vocab[w]] = (1+math.log(c))*math.log(n/df[w])
    X /= np.linalg.norm(X, axis=1, keepdims=True)+1e-9
    lab = -np.ones(n, int); k = 0
    for i in range(n):
        if lab[i] < 0:
            m = (X @ X[i] >= thr) & (lab < 0); m[i] = True; lab[m] = k; k += 1
    return dict(zip(ids, lab.tolist()))
