"""Cụm giáo viên trích dẫn trong lời giải thích VÀ bị bỏ khỏi bản sửa = tín hiệu lỗi có chủ đích."""
from common import *
D=load_essays();M=load_micro();T=topic_clusters(D)
B=C.defaultdict(lambda:[set(),0,C.Counter()])
for m in M:
  o=' '+' '.join(words(m['o']))+' ';c=' '+' '.join(words(m['c']))+' '
  qs=[' '.join(words(q)) for q in quotes(m['why'])]; good=[q for q in qs if q and f' {q} ' in c and f' {q} ' not in o]
  for q in {q for q in qs if q and f' {q} ' in o and f' {q} ' not in c}:
    b=B[q];b[0].add(m['doc']);b[1]+=1;b[2].update(good[:1])
rows=sorted(B.items(),key=lambda x:-len(x[1][0]))
with open(ROOT/'work/blamed_dev.tsv','w') as f:
  for q,b in rows:
    if len(b[0])>=2: f.write('\t'.join([q,str(len(b[0])),str(b[1]),str(len({T[d] for d in b[0]})),' / '.join(k for k,_ in b[2].most_common(2))])+'\n')
