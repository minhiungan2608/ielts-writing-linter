"""(1) Mức nền: cụm 2 từ NGẪU NHIÊN trong bài có bao nhiêu % 'nằm trong edit' / 'biến mất ở bản sửa'?
(2) Bao nhiêu % edit có ít nhất 1 cảnh báo v0.1 trỏ đúng chỗ giáo viên đã sửa?"""
from common import *
import random
random.seed(0);D=load_essays();M=load_micro();Ms=C.defaultdict(list)
for m in M: Ms[m['doc']].append(m)
norm=lambda q:re.sub(r'\s+',' ',q.lower());n=ie=fx=0
for d,r in D.items():
    t=r['essay_text'];X=[(x.start(),x.end()) for x in re.finditer(r"(?=(\b[A-Za-z']+ [A-Za-z']+))",t)]
    sp=[x.span(1) for x in re.finditer(r"(?=(\b[A-Za-z']+ [A-Za-z']+))",t)]
    for a,b in random.sample(sp,min(20,len(sp))):
        cov=[m for m in Ms[d] if m['span'][0]<b and m['span'][1]>a];n+=1;ie+=bool(cov);fx+=any(norm(t[a:b]) not in norm(m['c']) for m in cov)
print(f'BASELINE random bigram: in-edit {100*ie/n:.1f}%  fixed {100*fx/n:.1f}%  (n={n})')
L={(d,i):(p,g) for d,i,p,g in json.load(open(ROOT/'work/labels_dev.json'))}
H=json.load(open(ROOT/'work/hits_v01.json'));sev={b['rule_id']:b['severity'] for b in json.load(open(ROOT/'rules_bank.draft.json'))['rules']}
for name,ok in (('error',{'error'}),('error+warn',{'error','warn'}),('all',{'error','warn','info'})):
    hit={(h[1],i) for h in H if sev[h[0]] in ok and not h[0].startswith('diag') for i in h[8]}
    tot=C.Counter(g for p,g in L.values());c=C.Counter(L[k][1] for k in hit);cl=C.Counter(L[k][0] for k in hit);tl=C.Counter(p for p,g in L.values())
    print(name,'edits captured',len(hit),f'{100*len(hit)/len(L):.2f}%',{g:f'{c[g]}/{tot[g]}={100*c[g]/tot[g]:.1f}%' for g in tot});print('   ',{k:f'{100*v/tl[k]:.0f}%' for k,v in cl.most_common()})
    dd=C.Counter(h[1] for h in H if sev[h[0]] in ok);print('    essays with >=1 alert',f'{100*len(dd)/len(D):.1f}%','alerts/essay',round(sum(dd.values())/len(D),2))
