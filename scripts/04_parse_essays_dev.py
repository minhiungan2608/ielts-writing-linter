"""Parse nguyên văn bài DEV bằng spaCy, cache DocBin; đo luôn latency parse 1 tiến trình."""
from common import *
import multiprocessing as mp, spacy, time
from spacy.tokens import DocBin
def work(a):
    k,items=a; nlp=spacy.load('en_core_web_sm',disable=['ner']); db=DocBin(store_user_data=True)
    for (d,t),doc in zip(items,nlp.pipe([t for _,t in items],batch_size=16)):
        doc.user_data['id']=d; db.add(doc)
    db.to_disk(ROOT/f'work/dev_{k}.spacy')
if __name__=='__main__':
    D=load_essays('dev'); it=[(d,r['essay_text']) for d,r in D.items()]
    with mp.Pool(6) as p: p.map(work,[(k,it[k::6]) for k in range(6)])
    nlp=spacy.load('en_core_web_sm',disable=['ner']); nlp('warm up'); T=[]
    for _,t in it[:200]:
        s=time.perf_counter(); nlp(t); T.append(1000*(time.perf_counter()-s))
    T.sort(); print('spaCy ms/essay p50 %.1f p95 %.1f'%(T[100],T[190]))
