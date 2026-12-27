"""Top cụm lỗi (DEV). Một edit được đếm cho pattern khi: khớp ở original, KHÔNG còn ở revised, và lời giải thích của giáo viên
nhắc đúng cụm/loại lỗi đó. Tỷ lệ học viên = số bài/2284 (corpus không có learner_id nên coi 1 bài = 1 học viên)."""
from common import *
I=re.I; D=load_essays(); M=load_micro(); T=topic_clusters(D); N=len(D)
BANK={b['rule_id']:b for b in json.load(open(ROOT/'rules_bank.draft.json'))['rules']}
P=[] # tên, regex original (None = chỉ dùng cue), cue lời giải thích, nhóm
def q(name,words_,g): P.append((name,re.compile(r"\b(?:"+words_+r")\b",I),'QUOTE',g))
def c(name,cue,g,orx=None,rev=None): P.append((name,re.compile(orx,I) if orx else None,re.compile(cue,I),g,re.compile(rev,I) if rev else None))
for n,w,g in [("However đặt sai/thừa/lặp","however","P"),("On the other hand không có vế đối","on the other hand","P"),("Firstly/First of all/To begin with máy móc","firstly|first of all|to begin with|first and foremost|to commence with","P"),
("Furthermore/Moreover chồng từ nối","furthermore|moreover","P"),("Secondly/Lastly/Finally đánh số ý","secondly|thirdly|lastly|finally","P"),("In addition/Additionally/Besides","in addition|additionally|besides","P"),
("As a result/Therefore/Consequently sai quan hệ","as a result|therefore|consequently|hence|thus","P"),("On the contrary dùng thay by contrast","on the contrary","P"),("Meanwhile/Whereas dùng sai chức năng","meanwhile|whereas","G"),
("Respectively gây rối","respectively","G"),("amount/number/quantity lẫn nhau","amounts?|quantity|quantities","P"),("ratio/percentage/proportion/rate lẫn nhau","ratios?|rates?|percentages?|proportions?","G"),
("It mơ hồ quy chiếu","it","G"),("They/them mơ hồ quy chiếu","they|them","G"),("This/these thiếu danh từ","this|these","G"),("a lot of / lots of / a lot","a lot of|lots of|a lot","P"),("kids/folks/moms/dads","kids?|folks?|moms?|dads?|guys","P"),
("the given/provided chart","(?:the )?(?:given|provided)","P"),("It can be seen that / it is clear that","it can be (?:clearly )?seen(?: that)?|it is (?:clear|obvious|evident|noticeable|true) that|we can see(?: that)?|as can be seen","P"),
("In my opinion + I think/agree","in my opinion(?:,? i \\w+(?: \\w+)?)?|i think|personally","P"),("etc / and so on / and many more","etc|and so on|and many more","P"),("This essay will / In this essay","this essay(?: will)?(?: \\w+)?|in this essay|i will (?:discuss|explain|argue)","P"),
("nowadays/these days thừa","nowadays|these days|in recent years","P"),("incline = tăng","inclin(?:e|ed|es|ing)","P"),("significantly/dramatically quá mức số liệu","significant(?:ly)?|dramatic(?:ally)?|slight(?:ly)?|drastic(?:ally)?","G"),
("due to the fact that / the fact that","(?:due to )?the fact that|because of the fact that","P"),("trend dùng sai","trends?","G"),("problem/issue/thing chung chung","problems?|issues?|things?","G"),("ngôi you/we trong bài học thuật","you|your|we|us|our","P"),
("the former / the latter khó dõi","the former|the latter","G"),("like thay such as","like","G"),("Interestingly/Surprisingly/Notably cảm tính","interestingly|surprisingly|notably|remarkably|obviously|undoubtedly","P"),
("time period / period of time / in the year","period of time|time period|in the year|the year","P"),("would/will/could dùng sai","would|will|could","G"),("majority dùng sai","(?:the )?majority","G"),("always/never/all tuyệt đối hóa","always|never|everyone|all","G")]: q(n,w,g)
c("Thiếu/thừa/sai mạo từ",r"mạo từ|(thừa|thiếu|cần|bỏ|không cần|không dùng) '(the|an?)'","G")
c("Danh từ đếm được để số ít",r"(cần|phải|dùng|ở|chia) (dạng )?số nhiều|số nhiều '","G")
c("Sai chính tả",r"chính tả|đánh máy|lỗi gõ|không tồn tại","P")
c("Chủ–vị không hòa hợp",r"chủ ngữ[^.;]{0,40}(số ít|số nhiều)|hòa hợp|chia số (ít|nhiều)|(không )?đi với '(is|are|was|were|has|have)'","P")
c("Comma splice / nối câu bằng dấu phẩy",r"nối[^.;]{0,40}dấu phẩy|dấu phẩy[^.;]{0,30}(nối|không đủ)|comma splice|câu độc lập|mệnh đề độc lập","P")
c("Thiếu/thừa dấu phẩy khác",r"(thiếu|thừa|cần|bỏ|thêm|không (có|cần|đặt|dùng)) dấu phẩy","P")
c("Danh từ không đếm được dùng sai",r"không đếm được","P")
c("Thiếu động từ / câu cụt",r"thiếu (động từ|chủ ngữ|trợ động từ|vị ngữ|mệnh đề chính)|mảnh câu|chưa thành câu|không có (động từ|mệnh đề chính)","G")
c("Hai động từ chính trong một mệnh đề",r"hai động từ( chính)?|chồng[^.;]{0,15}động từ","G")
c("Hiện tại ↔ quá khứ khi tả số liệu",r"quá khứ( đơn)?|hiện tại( đơn)?","G",r"\b(is|are|has|have|\w+s|\w+)\b")
c("Hiện tại hoàn thành / quá khứ hoàn thành",r"hoàn thành","G")
c("Phân từ treo",r"treo|lơ lửng|(chủ ngữ ngầm)|bổ nghĩa nhầm|gắn nhầm","G")
c("Không song song",r"song song","G")
c("Sai từ loại (danh/tính/trạng/động)",r"'[^']+' là (danh|tính|trạng|động) từ|cần (danh|tính|trạng|động) từ|sai từ loại","G")
c("% thay vì percentage points",r"điểm phần trăm|percentage point","P",None,None)
c("Sở hữu cách",r"sở hữu","P")
c("Viết hoa",r"viết hoa","P")
c("Gạch nối tính từ ghép",r"gạch nối","P")
c("Sai giới từ sau danh/động/tính từ",r"giới từ|đi với '(in|on|at|of|to|for|with|by|from|about|into)'","P")
c("Nội động từ dùng bị động",r"nội động từ|không dùng (ở )?(thể )?bị động|không (có|chia) (thể )?bị động","P")
c("Viết tắt n't/'s",r"viết tắt|dạng rút gọn|dạng đầy đủ","P",r"n['’]t\b|['’](s|re|ve|ll)\b")
c("between…to / from…and",r"between|from","P",r"\bbetween\b[^.]{1,30}\d (to|until|till)\b|\bfrom (19|20)\d\d (and|until)")
c("millions/thousands sau con số",r"million|thousand|billion","P",r"\d (millions|billions|thousands)\b")
c("a ↔ an",r"\ban?\b","P",r"\ba (?!uni|use|eu|one)[aeiou]\w+|\ban [bcdfgjklmnpqrstvwxz]\w+")
c("Following by / comparing to",r"follow|compar","P",r"following by|comparing (to|with)|followed with|compare to")
R=[]
for p in P:
    name,rx_,cue,g=p[:4]; rv=p[4] if len(p)>4 else None; docs=C.Counter(); n=0; ex=None
    for m in M:
        if cue=='QUOTE':
            ok=any(rx_.fullmatch(z.strip()) for z in quotes(m['why'])); x=rx_.search(m['o'])
            ok=ok and x and len(rx_.findall(m['c']))<len(rx_.findall(m['o']))
        else: ok=cue.search(m['why']) and (rx_ is None or (rx_.search(m['o']) and (len(rx_.findall(m['c']))<len(rx_.findall(m['o'])) or 'Hiện tại' in name)))
        if ok:
            n+=1;docs[m['doc']]+=1
            if len(m['o'])<60 and len(m['c'])<70 and ex is None: ex=m['o']+' → '+m['c']
    t=C.Counter(T[d] for d in docs); R.append((name,g,n,len(docs),100*len(docs)/N,max(t.values(),default=0)/max(1,len(docs)),len(t),ex))
R.sort(key=lambda r:-r[3]); R=R[:50]
with open(ROOT/'reports/top50_patterns.tsv','w') as f:
    f.write('hạng\tpattern\tnhóm\tedits\tbài\t% học viên\t% trong đề phổ biến nhất\tsố đề\tví dụ\n')
    for i,r in enumerate(R,1): f.write(f"{i}\t{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]:.1f}\t{100*r[5]:.0f}\t{r[6]}\t{r[7] or ''}\n")
for i,r in enumerate(R,1): print(i,r[0],r[1],r[2],r[3],f'{r[4]:.1f}%',f'top-topic {100*r[5]:.0f}%')
# lọc theo đề
B=[l.rstrip('\n').split('\t') for l in open(ROOT/'work/blamed_dev.tsv')]; cand=[b for b in B if int(b[1])>=3]
docs_of=C.defaultdict(set)
for m in M:
    for z in quotes(m['why']): docs_of[' '.join(words(z))].add(m['doc'])
drop=[]
for b in cand:
    ds=[d for d in docs_of[b[0]]]; s=max(C.Counter(T[d] for d in ds).values())/len(ds)
    if s>1/3: drop.append((b[0],int(b[1]),round(s,2)))
print('blamed phrases >=3 docs:',len(cand),'dropped topic-bound:',len(drop),drop[:25])
one=sum(1 for l in B if int(l[1])>=5);print('phrases blamed in >=5 docs',one,'; >=2 docs',len(B))
