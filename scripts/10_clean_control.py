"""Đối chứng sạch: chạy bank nháp trên upgraded_text của DEV. Cảnh báo ở đây ~ báo oan."""
import importlib.util, multiprocessing as mp
from common import *
s=importlib.util.spec_from_file_location('probe',ROOT/'scripts/07_probe_v01.py'); pr=importlib.util.module_from_spec(s); s.loader.exec_module(pr)
def work(k):
    import spacy; from wordfreq import top_n_list, zipf_frequency
    V={w:zipf_frequency(w,'en') for w in top_n_list('en',60000)}; z=lambda w:V.get(w,0)
    nlp=spacy.load('en_core_web_sm',disable=['ner']); D=list(load_essays('dev').values())[k::6]; out=[];w=0
    for r,doc in zip(D,nlp.pipe([r['upgraded_text'] for r in D],batch_size=32)):
        w+=len(doc.text.split())
        out+=[(q,r['doc_id'],doc.text[a:b],doc.text[max(0,a-45):b+45].replace('\n',' ')) for q,a,b in pr.run_doc(doc,r['task_type'],z)]
    return out,w
if __name__=='__main__':
    with mp.Pool(6) as p: R=p.map(work,range(6))
    H=[h for r,_ in R for h in r]; W=sum(w for _,w in R); sev={b['rule_id']:b['severity'] for b in pr.BANK}
    json.dump(H,open(ROOT/'work/hits_clean.json','w'),ensure_ascii=False)
    WO=sum(len(r['essay_text'].split()) for r in load_essays('dev').values()); O=json.load(open(ROOT/'work/hits_v01.json'))
    for lv in ('error','warn','info'):
        a=sum(sev[h[0]]==lv for h in H);b=sum(sev[h[0]]==lv for h in O);da=len({h[1] for h in H if sev[h[0]]==lv});print(lv,'clean',a,f'{1000*a/W:.3f}/1k words, {100*da/2284:.1f}% docs','| student',b,f'{1000*b/WO:.3f}/1k words')
    c=C.Counter(h[0] for h in H);o=C.Counter(h[0] for h in O)
    for r in sev: print(f'{r:24}{sev[r]:6} student {o[r]:4} clean {c[r]:4}')
    seen=C.Counter()
    for h in H:
        if sev[h[0]]=='error' and h[0]!='diag.length' and seen[h[0]]<7: seen[h[0]]+=1; print('  FP?',h[0],'|',h[2][:40],'|',h[3])
