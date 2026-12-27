"""Phân loại nguyên nhân lỗi của từng edit (DEV) theo lời giải thích của giáo viên + micro-diff.
primary = lý do được nêu ĐẦU TIÊN; any = mọi lý do được nhắc."""
from common import *
I=re.I
# (mã, nhóm, regex) - thứ tự = ưu tiên khi trùng vị trí. Nhóm: P=Pure Code, G=GECToR, S=viết lại/văn phong, X=nội dung
CUES=[
('double_conj','P',r"(although|though|because|since|despite|in spite of)\b[^.;]{0,60}(không (đi|dùng|kết hợp)[^.;]{0,20}(but|so|mệnh đề)|theo sau (là|phải)|cần (danh từ|cụm danh|V-ing)|đi với danh từ|\+ ?(danh|clause|mệnh))"),
('spelling','P',r"chính tả|đánh máy|viết sai|dính chữ|gõ (nhầm|sai)|không phải (là )?(một )?từ (tiếng Anh|có thật)|không có từ|từ '[^']+' không tồn tại|'[^']+' không tồn tại"),
('orth','P',r"viết hoa|khoảng trắng|gạch nối|viết liền|viết rời|viết tách|dấu (phẩy ngăn|chấm thập phân)|số thập phân"),
('uncountable','P',r"không đếm được|không (có|thêm|dùng) (dạng )?(-?'?s'?\b|số nhiều)"),
('sva','P',r"chủ ngữ[^.;]{0,40}(số ít|số nhiều)|(số ít|số nhiều)[^.;]{0,30}(động từ|đi với '?(is|are|was|were|has|have)\b)|động từ[^.;]{0,20}chia số (ít|nhiều)|hòa hợp|hoà hợp|đi với '(is|are|was|were|has|have)'|không đi với '(is|are|was|were|has|have)'|there (is|are|was|were)'? [^.;]{0,20}(đi với|không)"),
('punct','P',r"dấu (phẩy|chấm|câu|hai chấm)|chấm phẩy|comma splice|(nối|dán)[^.;]{0,15} chỉ bằng"),
('informal','P',r"khẩu ngữ|văn nói|thân mật|trang trọng|suồng sã|viết tắt|dạng rút gọn|\bsáo\b|sáo rỗng|cliché|khuôn mẫu|học thuộc|câu mẫu|theo khuôn"),
('connector','P',r"từ nối|cụm nối|trạng từ đầu câu|đánh số|khung liệt kê|bỏ '(moreover|furthermore|firstly|secondly|lastly|in addition|besides|additionally|therefore|consequently|as a result)'"),
('repetition','P',r"\blặp|nhắc lại|trùng nghĩa|thừa nghĩa|\btrùng\b|xuất hiện (hai|ba|bốn|năm|\d+) lần|đã dùng"),
('fixed_prep','P',r"giới từ|đi với '(in|on|at|of|to|for|with|by|from|about|into|over|between|towards?)'|không đi với '(in|on|at|of|to|for|with|by|from|about|into)'|(cần|thừa|thiếu|dùng|bỏ) '(in|on|at|of|to|for|with|by|from)'"),
('collocation','P',r"kết hợp (từ|đúng|chuẩn)|sai kết hợp|collocation|cụm (cố định|chuẩn|đúng)|cụm từ (cố định|chuẩn|đúng)|(không )?đi với|không kết hợp"),
('verb_form','P',r"nguyên (thể|mẫu)|(modal|khuyết thiếu)|sau '(can|could|will|would|should|must|to|may|might|has|have|had|did|does|do)'|so sánh kép|hai (dấu hiệu )?so sánh|'more' [^.;]{0,20}(thừa|er\b)"),
('article','G',r"mạo từ|(thừa|thiếu|cần|bỏ|không (cần|dùng|có)) '(the|an?)'"),
('tense','G',r"\bthì\b(?! (bài|câu|người|đoạn|phải|mới|không|cần))|quá khứ|hiện tại (đơn|hoàn|tiếp)|tương lai"),
('noun_number','G',r"số nhiều|số ít|đếm được"),
('word_class','G',r"(là|dùng|cần|không phải) (một )?(danh từ|tính từ|trạng từ|động từ)|từ loại|nội động từ|ngoại động từ|bị động|chủ động"),
('structure','G',r"câu gốc (chồng|trộn|có hai)|thiếu (động từ|chủ ngữ|trợ động từ|vị ngữ|mệnh đề chính|tân ngữ)|(hai|thừa) động từ|vỡ (cấu trúc|câu)|sai cấu trúc|mảnh câu|chưa thành câu|song song|phân từ|mệnh đề|\btreo\b|V-ing|cấu trúc|sở hữu|tiền ngữ|quy chiếu|đại từ"),
('word_choice','G',r"nghĩa là|sai nghĩa|chính xác hơn|không tự nhiên|tự nhiên hơn|không (dùng|hợp|khớp|chỉ|nói)|nhầm|chỉ dùng|\btừ đúng|mơ hồ|gượng|sắc thái|nghe như|quá mạnh"),
('concise_style','S',r"\bgọn|rút gọn|dài dòng|vòng|rườm|\bthừa\b|trực tiếp hơn|danh từ hóa|đa dạng|nhịp|gộp|nhẹ hơn"),
]
CUES=[(a,b,re.compile(r,I)) for a,b,r in CUES]
CONTENT=re.compile(r"số liệu|con số|biểu đồ|bản đồ|sơ đồ|overview|lập trường|luận điểm|dẫn chứng|\bđề\b|câu chủ đề|kết bài|mở bài|bằng chứng|quá chung|bỏ sót|đơn vị|nguyên nhân|người đọc|lập luận|phản biện|bao quát|suy đoán|thân bài|đoạn",I)
def classify(m):
    unq=m['why']; hits=[]
    for k,(a,g,r) in enumerate(CUES):
        x=r.search(unq)
        if x: hits.append((x.start(),k,a,g))
    x=CONTENT.search(unq)
    if x: hits.append((x.start(),99,'content','X'))
    ling=[h for h in hits if h[3]!='X']
    # edit TR/TA: giáo viên chấm vì nội dung -> chỉ tính là lỗi ngôn ngữ nếu lý do đầu tiên là ngôn ngữ dạng P/G
    if not hits: p=('content','X') if m['cat'] in('TR','TA') else ('coherence','X') if m['cat']=='CC' else ('other_contextual','G')
    else:
        # gộp các cue nằm sát nhau (<=25 ký tự): ưu tiên theo thứ tự CUES
        s0=min(h[0] for h in hits); h=min((h for h in hits if h[0]<=s0+25),key=lambda h:h[1]); p=(h[2],h[3])
        if m['cat'] in('TR','TA') and p[1] in 'S': p=('content','X')
        if m['cat'] in('TR','TA') and p[0] in('repetition','connector','word_choice','structure','word_class','tense') and CONTENT.search(unq): p=('content','X')
    return p,{(h[2],h[3]) for h in hits}
if __name__=='__main__':
    M=load_micro();n=len(M);prim=C.Counter();anyc=C.Counter();gp=C.Counter();ga=C.Counter();docs=C.defaultdict(set);bycat=C.Counter()
    out=[]
    for m in M:
        p,a=classify(m);prim[p]+=1;gp[p[1]]+=1;bycat[(m['cat'],p[1])]+=1
        for x in a: anyc[x]+=1;docs[x].add(m['doc'])
        for g in {x[1] for x in a}: ga[g]+=1
        out.append(p)
    print('N',n);print('PRIMARY',{k:(v,round(100*v/n,2)) for k,v in gp.most_common()});print('ANY',{k:(v,round(100*v/n,2)) for k,v in ga.most_common()})
    for k,v in prim.most_common(): print(f"{k[1]} {k[0]:20} primary {v:5} {100*v/n:5.2f}% | any {anyc[k]:5} {100*anyc[k]/n:5.2f}% | docs {len(docs[k])/2284*100:.1f}%")
    print({f'{a}-{b}':v for (a,b),v in sorted(bycat.items())})
    json.dump([(m['doc'],m['i'],*p) for m,p in zip(M,out)],open(ROOT/'work/labels_dev.json','w'))
