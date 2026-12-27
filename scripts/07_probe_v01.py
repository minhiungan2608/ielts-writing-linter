"""Chạy thử bank nháp trên DEV để lấy số liệu duyệt rule. Bản thử nghiệm, chưa phải engine."""
from common import *
import multiprocessing as mp, spacy, time
from spacy.tokens import DocBin
from wordfreq import zipf_frequency, top_n_list
BANK=json.load(open(ROOT/'rules_bank.draft.json'))['rules']
ACTIVE={b['rule_id'] for b in BANK}
RX=[(b['rule_id'],re.compile(b['matcher']['pattern'],0 if b['matcher']['case_sensitive'] else re.I),re.compile(b['matcher']['exclude'],re.I if not b['matcher']['case_sensitive'] else 0) if b['matcher'].get('exclude') else None,b['matcher'].get('pos_not')) for b in BANK if b['matcher']['type']=='regex']
FIN=('VBZ','VBP','VBD','MD'); SUBJ=('nsubj','nsubjpass'); LINK='however therefore moreover furthermore nevertheless consequently thus hence'.split()
OPEN=re.compile(r"^(however|moreover|furthermore|in addition|additionally|therefore|thus|hence|consequently|as a result|for example|for instance|firstly|secondly|thirdly|finally|lastly|besides|on the other hand|on the one hand|in contrast|by contrast|in conclusion|overall|meanwhile|nevertheless|similarly|first of all|to begin with)\b",re.I)
AL='abcdefghijklmnopqrstuvwxyz'
def ed1(w):
    S=[(w[:i],w[i:]) for i in range(len(w)+1)]
    return {a+b[1:] for a,b in S if b}|{a+b[1]+b[0]+b[2:] for a,b in S if len(b)>1}|{a+c+b[1:] for a,b in S if b for c in AL}|{a+c+b for a,b in S for c in AL}
_c={}
def spell(w,z):
    if w not in _c:
        _c[w]=None
        if zipf_frequency(w,'en')<1.6:
            k=max(ed1(w),key=z)
            # bỏ qua khi chỉ khác ở hậu tố hoặc là biến thể của từ có thật
            if z(k)>=3.6 and not (w.endswith('s') and w[:-1]==k) and not re.match(r'(un|re|non|over|under|mis|pre|inter|micro|multi)',w) : _c[w]=k
    return _c[w]
LEXN={'type','kind','reason','purpose','country','factor','area','method','problem','city','level','sector','period','resource','number','worker','diagram','road','place','way','group','category','advantage','disadvantage','benefit','activity','person','student','product','change','issue','skill','job','year','thing','example','company','service','sport','source','region','device','trend','side','mother','house','event','animal','idea'}
def syn(doc,z):
    L=len(doc); at=lambda i:doc[i] if 0<=i<L else None
    for s in doc.sents:
        t=[x for x in s if not x.is_space]
        if not t: continue
        f=t[0].lower_
        if f in('although','though'):
            for x in t[1:]:
                if x.lower_=='but' and doc[x.i-1].text==',' and at(x.i-2) is not None and at(x.i+1) is not None and any(y.dep_ in SUBJ and y.i>x.i and y.i<x.i+5 for y in t) and sum(y.text==',' for y in t if y.i<x.i)==1: yield 'syn.double-conj',t[0].i,x.i+1;break
        if f in('because','since'):
            for x in t[1:]:
                if x.lower_=='so' and doc[x.i-1].text==',' and at(x.i+1) is not None and at(x.i+1).tag_ not in('IN','VBZ','VBP','RB','JJ') and sum(y.text==',' for y in t if y.i<x.i)<=2: yield 'syn.double-conj',t[0].i,x.i+1;break
        if f in('although','whereas','while','because') and t[-1].text=='.' and not any(x.text in ',;:' for x in t[2:]) and sum(x.dep_ in SUBJ or x.dep_=='expl' for x in t)==1 and any(x.tag_ in FIN for x in t) and sum(x.tag_ in FIN for x in t)<=2 and len(t)<=25: yield 'syn.fragment',t[0].i,t[-1].i+1
        for x in t:
            p=at(x.i-1)
            if p is None or p.i<=s.start or p.text!=',': continue
            pre=[y for y in t if y.i<p.i]
            main=any(y.dep_ in SUBJ or y.dep_=='expl' for y in pre) and any(y.tag_ in FIN for y in pre)
            subord=any(y.lower_ in('if','when','while','as','although','though','because','since','whereas','once','after','before','unless','whether','until','despite') for y in pre)
            nx=at(x.i+1)
            if x.lower_ in LINK and nx is not None and main and not subord and pre[-1].tag_ not in FIN and pre[-1].pos_ not in('CCONJ','ADP'):
                j=nx.i+1 if nx.text==',' else nx.i; a=at(j)
                if a is not None and a.lower_ in('the','it','they','there','this','these','we','he','she','i','many','some','people','a') and any(y.dep_ in SUBJ+('expl',) and j<=y.i<j+6 for y in t):
                    yield 'syn.linker-splice',p.i,j+1
            if x.lower_ in('it','they','he','she','this','there') and nx is not None and nx.tag_ in FIN and main and not subord and len(pre)>=4 and pre[0].pos_ in('NOUN','PRON','DET','PROPN','ADJ') and not any(y.tag_ in('WDT','WP','WRB') or y.lower_ in('that','say','argue','believe','think','thinks','and','but','so') or y.text in ':";“”' for y in pre) and not any(y.text==',' for y in pre) and pre[0].lower_ not in('overall','all','more','what','most','last','first'):
                yield 'syn.comma-splice',p.i,x.i+2
    for x in doc:
        l=x.lower_; p=at(x.i-1); n=at(x.i+1); m=at(x.i+2)
        if x.is_lower and x.is_alpha and len(l)>=5 and spell(l,z): yield 'lex.spelling',x.i,x.i+1
        if n is None or m is None: continue
        if l=='despite' and n.lower_ in('it','they','he','she','we','there','people') and m.tag_ in FIN: yield 'syn.despite-clause',x.i,x.i+3
        inf=('put','set','cut','hit','cost','let','spread','read','hurt')
        if x.tag_=='MD' and l not in("'d",'’d','need') or l in('do','does','did') and n.lower_ in('not',"n't",'n’t'):
            j=n
            while j.tag_=='RB' and at(j.i+1) is not None: j=at(j.i+1)
            if j.tag_ in('VBZ','VBD') and j.pos_ in('VERB','AUX') and j.i-x.i<=2 and j.lower_ not in inf: yield 'syn.modal-base',x.i,j.i+1
        if l=='to' and n.tag_ in('VBZ','VBD') and x.tag_=='TO' and n.lower_ not in inf: yield 'syn.modal-base',x.i,x.i+2
        if l in('is','are','was','were','be','been'):
            j=n
            while j.lower_ in('also','still','not','mainly','sharply') and at(j.i+1) is not None: j=at(j.i+1)
            if j.lower_ in('happened','occurred','appeared','disappeared','remained','existed','belong','belonged','consist','consisted','depend','happen','occur','remain','become') or j.lower_ in('rose','fell') and at(j.i+1) is not None and at(j.i+1).lower_ in('to','by','from','of','over','up') and doc[x.i-1].lower_!='there': yield 'syn.be-intransitive',x.i,j.i+1
        if l=='there' and n.lower_ in('is','was') and (m.lower_ in('many','several','some','two','three','four','five','various','numerous','few') or m.lower_=='also' and at(x.i+3) is not None and at(x.i+3).lower_ in('many','several','some')):
            for j in range(x.i+3,min(x.i+6,L)):
                if doc[j].tag_=='NNS': yield 'syn.there-be',x.i,j+1;break
                if doc[j].pos_ not in('ADJ','NUM','ADV'): break
        if l=='there' and n.lower_ in('are','were') and m.lower_ in('a','an','another') and at(x.i+4) is not None:
            a=doc[x.i+3]; b=doc[x.i+4]
            if (a.tag_=='NN' and b.lower_!='of' and b.pos_!='NOUN' or a.tag_=='JJ' and b.tag_=='NN' and (at(x.i+5) is None or at(x.i+5).lower_!='of')) and a.lower_ not in('few','number','lot','couple','great','good','dozen','hundred','thousand','million'): yield 'syn.there-be',x.i,x.i+4
        first=(x.i==0 or p.pos_ in('PUNCT','SPACE','CCONJ') or p.lower_ in('because','although','while','when','since','as','that'))
        if x.dep_ in SUBJ and first:
            if l in('they','these','those','people') and n.lower_ in('is','was','has','does','goes','makes','needs') or l in('it','he','she','this','everyone','everybody') and n.lower_ in('are','were','have','do','make','help','need','cause','lead','show','bring','give','take','seem') and not any(y.lower_ in('if','wish','though','let','make','does','did','would','suggest','recommend','do') and y.i!=n.i for y in x.sent): yield 'syn.sva-pronoun',x.i,x.i+2
        if x.dep_ in SUBJ and x.tag_ in('NN','NNS') and n.tag_ in('VBZ','VBP') and (n==x.head or n.head==x.head and n.dep_ in('aux','auxpass')) and l not in('majority','number','percentage','proportion','people','police','data','media','half','rest','lot','staff','government','family','percent','%','team','aircraft','news','series','species','means','youth','public','third','quarter','minority','none','variety','range','politics','physics','robotics','economics','mathematics','statistics','sports','two','other','fish','group','years','months','days','hours','times','need','what','gains','sheep','crew','committee','couple','pair','press','forces','buying'):
            st=doc[x.left_edge.i]; b=at(st.i-1); sub=doc[st.i:x.i+1]
            ok=(b is None or b.pos_ in('PUNCT','SPACE','CCONJ') or b.lower_ in('because','although','while','when','as','whereas','that')) and not any(y.tag_ in('WP','WDT','VBG') for y in sub) and all(y.pos_ in('DET','ADJ','NOUN','PRON','PART','NUM','PROPN') and y.lower_ not in('and','or',',') for y in sub) and not any(c.dep_ in('conj','cc') for c in x.children) and z(l)>=3.5 and not n.lower_.startswith(("'",'’')) and not any(y.text in('-','%') for y in sub) and not(b is not None and b.pos_=='CCONJ' and at(b.i-1) is not None and at(b.i-1).pos_ in('NOUN','PROPN','ADJ'))
            if ok and (x.tag_=='NNS' and n.tag_=='VBZ' or x.tag_=='NN' and n.tag_=='VBP' and n.lower_ in('are','have','do','make','help','become','need','cause','lead','show','bring','give','take','play','remain','provide')): yield 'syn.sva-noun',st.i,x.i+2
        if l=='number' and p is not None and p.lower_=='the' and n.lower_=='of' and x.dep_ in SUBJ:
            v=x.head if x.head.lower_ in('are','were','have') else next((c for c in x.head.children if c.dep_ in('aux','auxpass') and c.lower_ in('are','were','have')),None)
            if v is not None and 0<v.i-x.i<9 and not any(c.dep_=='conj' for c in x.children) and not any(y.lower_ in('who','that','which') for y in doc[x.i:v.i]): yield 'syn.number-of-verb',x.i-1,v.i+1
        if l=='of' and p is not None and p.lower_=='one' and n.lower_ in('the','my','their','our','these','those','its','his'):
            j=x.i+2
            while j<L-1 and doc[j].tag_ in('JJ','JJS','RBS','RB'): j+=1
            if doc[j].tag_=='NN' and doc[j].lower_ in LEXN|{'cause','solution','feature','method','aspect','drawback','approach','effect','impact','concern','topic'} and doc[j+1].pos_ in('VERB','AUX','ADP','PUNCT','PRON','SCONJ'): yield 'syn.one-of',x.i-1,j+1
        if n.tag_=='NN' and n.lower_ in LEXN and m.pos_ in('VERB','AUX','ADP','PUNCT','CCONJ','SCONJ') and m.text not in('-','–') and (l in('many','several','various','numerous','these','those','few','two','three','four','five','six') or l=='different' and p is not None and p.lower_ not in('a','an','the','any','no','one','every','each','another','this','completely','very')) and not(p is not None and p.lower_ in('a','the') and l in('two','three','four','five','six')) and not any(y.lower_ in('per','year') for y in doc[x.i:x.i+3]): yield 'syn.det-noun',x.i,x.i+2
        if x.is_lower and l in('each','every','another','a') and n.tag_=='NNS' and n.lower_ not in('people','means','series','species','few','thousands','headquarters','crossroads','hundreds','lots','sports','days','percents','%','others','goods','gas') and m.text not in("'s",'’s',"'",'’','-') and m.tag_ not in('NN','NNS') and z(n.lower_)>3 and not(l=='a' and p is not None and p.lower_ in('group','country','company','school','class')): yield 'syn.det-noun',x.i,x.i+2
PP=re.compile(r"(\d+(?:\.\d+)?) ?%")
def diag(doc,task):
    S=[s for s in doc.sents if len(s)>2]
    for s in S:
        for x in re.finditer(r"\bby (?:about |around |approximately |roughly |nearly |almost )?(\d+(?:\.\d+)?) ?(?:%|percent\b|per cent\b)",s.text,re.I):
            ft=re.search(r"from (?:\w+ ){0,2}(\d+(?:\.\d+)?) ?%?(?: in \d{4})? to (?:\w+ ){0,2}(\d+(?:\.\d+)?) ?%",s.text,re.I)
            if ft and abs(abs(float(ft[1])-float(ft[2]))-float(x[1]))<=.55: yield 'diag.percent-point',s.start_char+x.start(),s.start_char+x.end()
    op=C.Counter();pos={}
    for s in S:
        x=OPEN.match(s.text.strip())
        if x: k=x[1].lower();op[k]+=1;pos[k]=(s.start_char,s.start_char+len(x[1]))
    for k,c in op.items():
        if c>=3: yield ('diag.linker-repeat',)+pos[k]
    if len(S)>=8 and sum(op.values())/len(S)>=.45: yield 'diag.linker-density',0,1
    if len(re.findall(r"\b[\w'’%-]+\b",doc.text))<(150 if task=='TASK_1' else 250): yield 'diag.length',0,1
    w=C.Counter(y.lemma_.lower() for y in doc if y.pos_ in('VERB','ADJ','ADV') and not y.is_stop and len(y)>4)
    for k,c in w.items():
        if c>=9: y=[y for y in doc if y.lemma_.lower()==k][-1]; yield 'diag.word-repeat',y.idx,y.idx+len(y)
def run_doc(doc,task,z):
    txt=doc.text; H=set()
    for r,p,ex,pn in RX:
        for x in p.finditer(txt):
            ctx=txt[max(0,x.start()-9):x.end()+12]
            if ex and ex.search(ctx): continue
            if pn:
                sp=doc.char_span(x.start(),x.end(),alignment_mode='expand')
                if sp is not None and any(y.pos_==pn for y in sp): continue
            H.add((r,x.start(),x.end()))
    for r,a,b in syn(doc,z): b=min(b,len(doc)); H.add((r,doc[a].idx,doc[b-1].idx+len(doc[b-1])))
    H|=set(diag(doc,task)); return sorted((h for h in H if h[0] in ACTIVE),key=lambda h:h[1])
def work(k):
    V={w:zipf_frequency(w,'en') for w in top_n_list('en',60000)}; z=lambda w:V.get(w,0)
    nlp=spacy.blank('en'); D=load_essays('dev'); Ms=C.defaultdict(list)
    for m in load_micro(): Ms[m['doc']].append(m)
    out=[];tm=[]; norm=lambda q:re.sub(r'\s+',' ',q.lower())
    for doc in DocBin().from_disk(ROOT/f'work/dev_{k}.spacy').get_docs(nlp.vocab):
        d=doc.user_data['id']; t0=time.perf_counter(); H=run_doc(doc,D[d]['task_type'],z); tm.append(1e3*(time.perf_counter()-t0))
        for r,a,b in H:
            s=doc.text[a:b]; cov=[m for m in Ms[d] if m['span'][0]<b and m['span'][1]>a]
            fx=[m for m in cov if norm(s) not in norm(m['c'])]
            out.append((r,d,a,b,s,doc.text[max(0,a-60):b+55].replace('\n',' '),len(cov)>0,len(fx)>0,[m['i'] for m in fx]))
    return out,tm
if __name__=='__main__':
    with mp.Pool(6) as p: R=p.map(work,range(6))
    H=[h for r,_ in R for h in r]; tm=sorted(t for _,x in R for t in x); json.dump(H,open(ROOT/'work/hits_v01.json','w'),ensure_ascii=False)
    print('rules-only ms p50 %.1f p95 %.1f'%(tm[len(tm)//2],tm[int(.95*len(tm))]))
    g=C.defaultdict(list)
    for h in H:g[h[0]].append(h)
    for b in BANK:
        h=g.get(b['rule_id'],[]);n=len(h) or 1
        print(f"{b['rule_id']:24}{b['severity']:6}{len(h):5} hits {len({x[1] for x in h}):4} docs | in-edit {100*sum(x[6] for x in h)/n:3.0f}% fixed {100*sum(x[7] for x in h)/n:3.0f}%")
