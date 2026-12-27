"""Probe rule ứng viên trên DEV (KHÔNG phải engine). Với mỗi hit ghi: nằm trong edit? đã bị sửa? giáo viên có nêu đúng chỗ?
fixed = nằm trong edit và chuỗi khớp không còn trong bản sửa. targeted = lời giải thích trích dẫn trúng chuỗi khớp / nêu đúng loại lỗi."""
from common import *
import multiprocessing as mp, spacy, time
from spacy.tokens import DocBin
from wordfreq import zipf_frequency as zf
I=re.I
UNC=r"informations|knowledges|advices|equipments|furnitures|homeworks|evidences|feedbacks|softwares|hardwares|luggages|baggages|sceneries|machineries|staffs|pollutions|traffics|behaviou?rs|researches|trainings|progresses|labou?rs|transports|electricities|foods|leisures|wastes|consumptions|expenditures"
NAT=r"english|chinese|vietnamese|japanese|french|german|british|american|european|asian|african|australian|canadian|indian|italian|spanish|korean|america|europe|asia|africa|australia|canada|china|japan|india|france|germany|vietnam|london|january|february|april|june|july|august|september|october|november|december|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
PRON=r"it|they|he|she|we|you|there|this"
FIN=r"is|are|was|were|has|have|had|can|could|will|would|do|does|did|may|might|must|should"
RX={ # id: (pattern, cue giải thích)
'lex.a-an-vowel':(r"\ba (?=(?!uni|use|usu|uti|eu|one\b|once|ubiq|uk\b|ura)[aeiou][a-z]{2,})[a-z]+",r"\ban\b"),
'lex.an-consonant':(r"\ban (?=[bcdfgjklmnpqrstvwxyz][a-z]{2,}|uni[tvqfo]|use[fdr]|euro)[a-z]+",r"\ba\b"),
'lex.double-word':(r"\b(the|a|an|of|to|in|is|are|and|for|on|with|by|their|this|at|as|it|be|have|they|was|were|from) \1\b",r"lặp|hai (chữ|từ|lần)|liền"),
'lex.article-clash':(r"\b(the (a|an)|(a|an) the|(a|an|the) (this|these|those|their|its|our|my))\b",r"mạo từ|the|a"),
'lex.uncountable-s':(rf"\b({UNC})\b",r"không đếm được|số nhiều|-s|không có"),
'lex.number-millions':(r"\b(?:\d[\d.,]*|two|three|four|five|six|seven|eight|nine|ten) (?:millions|billions|thousands|hundreds|percents)\b",r"million|billion|thousand|số"),
'lex.discuss-about':(r"\b(discuss(?:es|ed|ing)? about|mention(?:s|ed|ing)? about|emphasi[sz]e(?:s|d)? on|emphasi[sz]ing on|despite of|in spite the|in term of|in regards to|with regards to|regardless the|according to me|in the other hand|on another hand|contribut(?:e|es|ed|ing) for|suffer(?:s|ed|ing)? of|depend(?:s|ed|ing)? of|consist(?:s|ed|ing)? in|contact(?:s|ed|ing)? with|lack(?:s|ed)? of|access(?:es|ed)? to|enter(?:s|ed|ing)? (?:in)?to|reach(?:es|ed|ing)? (?:at|to)|approach(?:es|ed)? to|affect(?:s|ed|ing)? (?:on|to)|influence(?:s|d)? to|comprise(?:s|d)? of|prefer(?:s|red)? [a-z]+ than|capable to|responsible of|good in|afraid to|interested on|different with|similar with|in the weekend|in nowadays|at last|on the opposite|by the contrary)\b",r"giới từ|đi với|thừa|đúng là|nghĩa"),
'lex.account-for-missing':(r"\baccount(?:s|ed|ing)? (?!for\b|to\b)(?:about|around|approximately|nearly|almost|just|only|over|\d|the|roughly|more|less|a |half)[a-z0-9%.]*",r"account|for"),
'lex.follow-by':(r"\b(?:following by|follow by|followed with|follows by|comparing (?:to|with)|compare (?:to|with) (?:the )?(?:19|20|other|figure))",r"followed|compared|phân từ|follow"),
'lex.between-to':(r"\bbetween (?:the (?:year|years) )?(?:\d[\d.,%]*) (?:to|until|till|-) (?:\d[\d.,%]*)",r"between|and"),
'lex.from-and':(r"\bfrom (?:the (?:year|years) )?(?:19|20)\d\d (?:and|until) (?:19|20)\d\d",r"from|to"),
'lex.the-decade':(r"\bin (?:19|20)\d0['’]?s\b",r"the|mạo từ"),
'lex.double-compar':(r"\bmore (?:better|worse|easier|cheaper|higher|lower|bigger|larger|faster|healthier|happier|safer|stronger|smaller|older|younger|greater|lesser|wider|longer|shorter|busier|richer|poorer)\b|\bthe most (?:highest|lowest|biggest|largest|easiest|best|greatest|cheapest|smallest)\b",r"so sánh|more|most|er"),
'lex.then-than':(r"\b(?:more|less|higher|lower|larger|greater|better|rather|fewer|bigger|smaller|other|older|cheaper) then\b",r"than"),
'lex.its-confusion':(r"\bit['’]s (?:own|peak|highest|lowest|population|role|effect|effects|impact|value|share|percentage|figure|benefits|advantages|drawbacks|citizens|people|economy|way|main)\b|\bits (?:a|an|the|not|very|important|necessary|been|clear|obvious|because|also|difficult|hard|possible|likely) ",r"its|sở hữu|it is"),
'lex.contraction':(r"\b(?:don|doesn|didn|can|couldn|won|wouldn|shouldn|isn|aren|wasn|weren|haven|hasn|hadn|mustn)['’]t\b|\b(?:i|you|we|they)['’](?:re|ve|ll|d|m)\b|\b(?:it|that|there|he|she|what|let)['’]s\b(?! (?:own|population|peak))",r"viết tắt|rút gọn|trang trọng|n't|đầy đủ|n’t"),
'lex.informal-word':(r"\b(?:kids?|folks?|moms?|dads?|guys?|gonna|wanna|gotta|stuff|cuz|cause of|plus points?|super|awesome|a bunch of|tons of|pros and cons|nowaday|flip side|cool|okay|ok|totally|crazy|mess(?:es|ed|ing)? up|meetups?|adverts?|reckon|get rid of)\b",r"khẩu ngữ|thân mật|trang trọng|văn nói|informal"),
'lex.lots-of':(r"\b(?:a lot of|lots of|a lot)\b",r"lot|thân mật|trang trọng|văn nói"),
'lex.etc':(r"\betc\b\.?|\band so on\b|\band so forth\b|\band many more\b|\.\.\.|…",r"etc|and so on|liệt kê|mơ hồ|and many more"),
'lex.cliche':(r"\b(?:in this day and age|double[- ]edged sword|last but not least|every coin has|two sides of|a plethora of|plethora|in a nutshell|hot topic|controversial (?:issue|topic)|heated (?:debate|discussion)|cannot be denied|it is undeniable|undeniabl[ey]|a myriad of|myriad|first and foremost|all in all|with the (?:rapid )?development of|by and large|to commence with|to begin with|needless to say|when it comes to|to recapitulate|the lion['’]s share|i opine|plays? (?:a|an) (?:crucial|vital|important|pivotal|key|significant) role)\b",r"sáo|khuôn|học thuộc|khẩu ngữ|máy móc|rỗng|dài dòng"),
'lex.template-essay':(r"\bthis essay (?:will|is going to|aims|would|shall|discusses|agrees|argues|delves|completely|strongly|firmly)\b|\bin this essay\b|\bi will (?:discuss|explain|elaborate)\b",r"báo dàn ý|this essay|khuôn|dàn ý"),
'lex.opinion-redundant':(r"\b(?:in my opinion|from my (?:perspective|point of view)|in my view|personally|to my mind),? i (?:\w+ )?(?:think|believe|agree|feel|consider|suppose|would|am)\b",r"trùng|thừa|in my opinion|lặp"),
'lex.table-chart':(r"\b(?:table (?:chart|graph)|percentum|the given|given (?:chart|graph|table|diagram|map|pie|bar|line|data|two|three)|provided (?:chart|graph|table|diagram|map|pie|bar|line|data))\b",r"given|provided|thừa|table|khuôn|percent"),
'lex.show-info-about':(r"\b(?:illustrat|show|give|provid|demonstrat|display|present|highlight|depict|describ|reveal)\w* (?:the |some |us )?(?:information|data|details?)\b(?: (?:about|on|regarding|of))?",r"vòng|thừa|rỗng|information|data|dài|compare|kết hợp|chung"),
'lex.see-that-frame':(r"\b(?:it can be (?:clearly |easily )?(?:seen|observed|noticed)|we can (?:clearly |easily )?(?:see|observe|notice)|it is (?:clear|obvious|evident|noticeable|apparent|clearly seen|observed) that|as (?:we can see|can be seen|is evident)|it is (?:important|worth)(?: to)? (?:not(?:e|ing)|mention(?:ing)?))",r"khung|thừa|bỏ|rỗng|đệm|không thêm|dài|cụm dẫn|cụm mở|can be seen"),
'lex.fact-that':(r"\b(?:due to the fact that|because of the fact that|owing to the fact that|the fact that|in order to|at the present time|in the event that|the reason (?:for this )?is because|the reason why)\b",r"gọn|dài|thừa|because|fact"),
'lex.tautology':(r"\b(?:solutions? to solve|graduated students|urban cit(?:y|ies)|free gifts?|future plans?|past history|reason .{1,30} is because|return back|repeat again|still remain(?:s|ed)?|rose up|rise up|raise up|increased up|(?:round|square|rectangular|oval) (?:in )?shape|in the year (?:of )?\d{4}|in year \d{4}|and also|period of time|time period|could possibly|may possibly|might possibly|famous celebrit\w+|close proximity|both .{1,20} as well as|final conclusion|(?:3|three|five|5|10|ten) years? period)\b",r"thừa|trùng|lặp|gọn|đã (có|mang|bao)"),
'lex.confusable':(r"\b(?:affects? on|effects? (?:people|children|our|their|the)|economic growth and economic|loose (?:their|its|the|weight)|adviced|in the long terms?|childrens|womens|mens|peoples|alot|aswell|eventhough|moreever|nowaday|inspite|thier|the elders|the youths?|elderlies)\b",r"."),
'lex.incline-noun':(r"\b(?:inclin(?:e|es|ed|ing)|upward|escalat\w+|skyrocket\w+|plummet\w+|plunge[ds]?|soar\w*|drastic(?:ally)?)\b",r"incline|mạnh|quá|nghĩa"),
'lex.amount-plural':(r"\bamounts? of (?:people|students|visitors|tourists|cars|children|passengers|vehicles|users|jobs|countries|houses|workers|calls|books|households|women|men|cups|customers|trips|graduates|employees|places|buildings|hours|players)\b",r"number|đếm được|amount"),
'lex.number-uncount':(r"\bnumbers? of (?:money|water|energy|electricity|information|waste|coal|oil|milk|pollution|time|traffic|food|consumption|production|meat|coffee|fuel|spending|income|percentage)\b",r"amount|không đếm|number"),
'orth.space-before-punct':(r"(?<=[A-Za-z0-9]) +[,;:.!?](?= |$|\n)",r"khoảng trắng|dấu"),
'orth.no-space-after':(r"[a-z]{2,}[,;](?=[A-Za-z])|(?<=[a-z]{2})\.(?=[A-Z][a-z])",r"khoảng trắng|dấu"),
'orth.lower-i':(r"(?<![\w.'’])i(?=[ '’](?!\.))(?!\.e)",r"viết hoa|\bI\b"),
'orth.sentence-lower':(r"(?<=[a-z]{3}[.!?] )[a-z]+(?= )",r"viết hoa"),
'orth.proper-lower':(rf"\b(?:{NAT})\b",r"viết hoa|tên riêng"),
'orth.decimal-comma':(r"(?<![\d,.])\d{1,3},\d{1,2}(?![\d,])\s?%?",r"dấu chấm|thập phân|phẩy"),
'orth.year-old-hyphen':(r"\b\d+[- ]years?[- ]olds? (?=[a-z])[a-z]+",r"gạch nối|year-old|years"),
'syn.linker-no-comma':(r"(?:(?<=\. )|(?<=\n)|(?<=^))(?:However|Moreover|Furthermore|In addition|In conclusion|For example|For instance|Therefore|As a result|Nevertheless|Additionally|Consequently|On the other hand|In contrast|Overall|Besides that|Firstly|Secondly|Finally) (?=(?:the|it|they|there|people|this|these|many|some|we|i|he|she|in|if|a|an)\b)[a-z]+",r"dấu phẩy|phẩy"),
'syn.linker-splice':(r"[a-z]{2,}, (?:however|therefore|moreover|furthermore|nevertheless|consequently|thus|hence|as a result|in addition),? (?:the|it|they|there|people|this|these|many|some|we|he|she|i|a|his|their|its|our|that)\b",r"dấu phẩy|nối|chấm|splice|độc lập"),
}
CASE={'orth.proper-lower','orth.lower-i','orth.sentence-lower','syn.linker-no-comma','orth.no-space-after','orth.space-before-punct'}
RXC={k:(re.compile(p,0 if k in CASE else I),re.compile(c,I)) for k,(p,c) in RX.items()}
SUBJ={'nsubj','nsubjpass'}
UNC1={'information','knowledge','advice','equipment','furniture','evidence','feedback','pollution','traffic','research','technology','water','electricity','energy','consumption','education'}
def syn(doc):
    for s in doc.sents:
        t=list(s); low=[x.lower_ for x in t]
        # Although/Because ... , but/so
        if low and t[0].lower_ in('although','though','even') :
            for x in t[1:]:
                if x.lower_=='but' and x.i>0 and doc[x.i-1].text==',' : yield 'syn.although-but',t[0].i,x.i+1;break
        if low and t[0].lower_ in('because','since','as') :
            for x in t[1:]:
                if x.lower_=='so' and doc[x.i-1].text==',' and x.i+1<len(doc) and doc[x.i+1].lower_!='that' : yield 'syn.because-so',t[0].i,x.i+1;break
        # mảnh câu bắt đầu bằng liên từ phụ thuộc
        if t[0].lower_ in('although','whereas','while','because') and s.root.tag_ in('VBP','VBZ','VBD') and not any(x.text==',' for x in t): yield 'syn.fragment-subord',t[0].i,s.end
        if not any(x.pos_ in('VERB','AUX') for x in t) and len(t)>=6 and t[-1].text=='.' : yield 'syn.fragment-noverb',s.start,s.end
        # ", it/they + V" comma splice
        for x in t:
            if x.lower_ in('it','they','he','she','this','there','we') and x.i-1>s.start and doc[x.i-1].text==',' and x.i+1<s.end and doc[x.i+1].tag_ in('VBZ','VBP','VBD','MD'):
                pre=[y for y in t if y.i<x.i-1]
                if pre and pre[0].pos_ in('NOUN','PRON','DET','PROPN','ADJ') and any(y.dep_ in SUBJ for y in pre) and any(y.tag_ in('VBZ','VBP','VBD','MD') for y in pre) and not any(y.dep_=='mark' or y.tag_ in('WDT','WP','WRB','CC','IN') and y.lower_ in('if','when','while','as','although','because','since','that','which','who','where','what','how','and','but','or','whereas','once','after','before','unless','whether','so') for y in pre) and not any(y.text==':' or y.text=='"' for y in pre):
                    yield 'syn.comma-splice-pron',x.i-1,x.i+2
    for x in doc:
        n=doc[x.i+1] if x.i+1<len(doc) else None; n2=doc[x.i+2] if x.i+2<len(doc) else None
        if n is None: continue
        l=x.lower_
        if l in('despite','of') and (l=='despite' or (x.i>1 and doc[x.i-1].lower_=='spite')) and n2 is not None:
            if n.lower_ in('it','they','he','she','we','there','people','many') and n2.tag_ in('VBZ','VBP','VBD','MD'): yield 'syn.despite-clause',x.i,x.i+3
        if x.tag_=='MD' and l not in("'d",'’d','need') :
            j=n
            while j.tag_=='RB' and j.i+1<len(doc): j=doc[j.i+1]
            if j.tag_ in('VBZ','VBD','VBG') and j.i-x.i<=2 and j.pos_ in('VERB','AUX') and j.lower_ not in('put','set','cut','hit','cost'): yield 'syn.modal-base',x.i,j.i+1
        if l in('do','does','did') and n.lower_ in('not',"n't",'n’t') and n2 is not None and n2.tag_ in('VBZ','VBD','VBN'): yield 'syn.do-not-base',x.i,x.i+3
        if l in('is','are','was','were','be','been') :
            j=n
            while j.tag_=='RB' and j.i+1<len(doc) and j.lower_!='not': j=doc[j.i+1]
            if j.lower_ in('happened','occurred','appeared','disappeared','remained','risen','existed','belong','belonged','consist','consisted','depend','rose','fell','fallen','declined','increased','decreased','fluctuated','happen','occur','remain','become','arisen','dropped','died') and j.lower_ in('happened','occurred','appeared','disappeared','remained','existed','belong','belonged','consist','consisted','depend','rose','fell','fluctuated','happen','occur','remain','become'): yield 'syn.be-intransitive',x.i,j.i+1
        if l in('have','has','had') and n.tag_=='VBD' and n.lower_ in('rose','became','went','did','saw','grew','fell','began','wrote','took','gave','chose','spoke','ate','drove','broke','came','ran','knew','showed','underwent','overtook','arose') and n.lower_!='showed': yield 'syn.perfect-pastform',x.i,x.i+2
        if l in('has','have') and n.lower_ in('increase','decrease','change','rise','grow','fall','develop','become','lead','cause') and n.lower_!='become' and n.pos_=='VERB': yield 'syn.perfect-baseform',x.i,x.i+2
        if l=='there' and n.lower_ in('is','was','has') and n2 is not None:
            j=n2
            while j.i+1<len(doc) and (j.pos_ in('ADJ','ADV','NUM') or j.lower_ in('many','several','some','a','lot','of','no')) and j.i<x.i+6 and j.lower_ not in('one','a','an'): j=doc[j.i+1]
            if n2.lower_ in('many','several','some','two','three','four','five','various','numerous','few','different','also') and j.tag_=='NNS' or (n2.tag_=='NNS'): yield 'syn.there-is-plural',x.i,j.i+1
        if l=='there' and n.lower_ in('are','were') and n2 is not None and n2.lower_ in('a','an','one','another') and doc[min(x.i+3,len(doc)-1)].lower_ not in('number','lot','few','variety','range','couple','great','wide','large','huge','significant','myriad','plethora','total','series','considerable','growing','small','good','whole','host','multitude','vast','substantial','plenty','bunch','handful','further','mere','staggering'): yield 'syn.there-are-singular',x.i,x.i+4
        if l in('people','children','they','we','these','those','many','men','women') and n.lower_ in('is','was','has','does','goes') and x.dep_ in SUBJ and (x.i==0 or doc[x.i-1].pos_ in('PUNCT','CCONJ','SCONJ','SPACE') or doc[x.i-1].tag_ in('JJ','DT') and (x.i<2 or doc[x.i-2].pos_ in('PUNCT','SPACE','CCONJ','SCONJ'))): yield 'syn.sva-plural-pron',x.i,x.i+2
        if l in('it','he','she','this','everyone','everybody','someone','somebody','nobody') and n.lower_ in('are','were','have','do','make','help','need','cause','lead','show','bring','give','take','go','seem') and x.dep_ in SUBJ and (x.i==0 or doc[x.i-1].pos_ in('PUNCT','CCONJ','SPACE') or doc[x.i-1].lower_ in('because','although','while','when','since','as')) and not any(y.lower_ in('if','wish','though','let','make','does','did','would','suggest','recommend') for y in x.sent): yield 'syn.sva-singular-pron',x.i,x.i+2
        if x.dep_ in SUBJ and x.tag_ in('NN','NNS') and x.head.i>x.i and x.head.i-x.i<=1 :
            v=x.head if x.head.tag_ in('VBZ','VBP') else None
            if v is None:
                v=next((c for c in x.head.children if c.dep_ in('aux','auxpass') and c.tag_ in('VBZ','VBP') and c.i==x.i+1),None)
            if v is not None and v.i==x.i+1 and not any(c.dep_ in('conj','cc') for c in x.children) and x.lower_ not in('majority','number','percentage','proportion','people','police','data','media','half','rest','lot','staff','government','family','percent','%','team','statistics','economics','news','series','species','means','youth','public','third','quarter','minority','none','variety','range'):
                if x.tag_=='NNS' and v.tag_=='VBZ' and v.lower_ not in("'s",'’s'): yield 'syn.sva-noun-adjacent',x.i,v.i+1
                if x.tag_=='NN' and v.tag_=='VBP' and v.lower_ not in("'re",'’re'): yield 'syn.sva-noun-adjacent',x.i,v.i+1
        if l=='number' and x.i>0 and doc[x.i-1].lower_=='the' and n.lower_=='of' and x.head.pos_ in('VERB','AUX') and x.dep_ in SUBJ:
            v=x.head if x.head.tag_ in('VBP',) or x.head.lower_=='were' else next((c for c in x.head.children if c.dep_ in('aux','auxpass') and c.lower_ in('are','were','have')),None)
            if v is not None and v.i>x.i and v.i-x.i<9 and not any(c.dep_=='conj' for c in x.children): yield 'syn.the-number-of-are',x.i-1,v.i+1
        if l=='of' and x.i>0 and doc[x.i-1].lower_=='one' and n.lower_ in('the','my','their','our','these','those','its','his'):
            j=n2
            while j is not None and j.i+1<len(doc) and j.pos_ in('ADJ','ADV') or (j is not None and j.tag_ in('JJS','RBS','VBN','JJ')): j=doc[j.i+1]
            if j is not None and j.tag_=='NN' and doc[min(j.i+1,len(doc)-1)].pos_ not in('NOUN','PROPN','ADJ','PUNCT') and doc[min(j.i+1,len(doc)-1)].tag_ not in('NN','NNS','HYPH','CC'): yield 'syn.one-of-singular',x.i-1,j.i+1
        if l in('many','several','various','numerous','these','those','few','two','three','four','five','six') and n.tag_=='NN' and n2 is not None and n2.pos_ in('VERB','AUX','ADP','PUNCT','CCONJ','SCONJ') and n2.text not in('-','–') and n.lower_ not in('people','percent','%','million','billion','thousand','hundred','per','day','youth','staff','sex','rest','aircraft','offspring','data','series','species','fish','sheep'): yield 'syn.plural-det-singular',x.i,x.i+2
        if l in('each','every','another','a','an') and n.tag_=='NNS' and n.lower_ not in('people','means','series','species','few','%','thousands','headquarters','crossroads','percent','hundreds','lots','data','others','percentages') and n2 is not None and n2.tag_ not in('NN','NNS','HYPH') : yield 'syn.singular-det-plural',x.i,x.i+2
        if l=='much' and n.tag_=='NNS': yield 'syn.much-plural',x.i,x.i+2
        if l=='to' and n.tag_ in('VBZ','VBD') and x.tag_=='TO' and n.lower_ not in('put','set','cut'): yield 'syn.to-inflected',x.i,x.i+2
        if l in('enjoy','avoid','consider','suggest','finish','mind','practise','practice','keep','enjoys','avoids','considers') and x.pos_=='VERB' and n.lower_=='to' and n2 is not None and n2.tag_=='VB': yield 'syn.verb-gerund',x.i,x.i+3
        if l in('make','makes','made','let','lets','making') and x.pos_=='VERB' and n2 is not None and n.lower_ in('people','them','us','children','students','it','him','her','you','me','individuals') and n2.lower_=='to': yield 'syn.make-sb-to',x.i,x.i+3
        if l=='people' and n.lower_=='who' and n2 is not None and n2.tag_=='VBZ' and n2.lower_ not in("'s",): yield 'syn.who-agreement',x.i,x.i+3
        if l in('different','many','various') and n.tag_=='NN' and n.lower_ in('type','kind','way','country','reason','place','factor','area','method','age','group','problem','purpose','city','level','sector') and n2 is not None and n2.pos_!='NOUN': yield 'syn.many-singular-lex',x.i,x.i+2
        if x.is_lower and x.is_alpha and len(l)>=5 and zf(l,'en')<1.6:
            yield 'lex.nonword',x.i,x.i+1
CUE={'syn.although-but':r"but|although|though",'syn.because-so':r"so|because",'syn.despite-clause':r"despite|spite",'syn.comma-splice-pron':r"dấu phẩy|chấm|nối|độc lập|hai câu",'syn.fragment-subord':r"mảnh|mệnh đề|thiếu|đứng một mình",'syn.fragment-noverb':r"thiếu|động từ|mảnh",'lex.nonword':r"chính tả|không tồn tại|đánh máy|gõ|không phải|dính"}
def run(k):
    nlp=spacy.blank('en'); D=load_essays('dev'); Ms=C.defaultdict(list)
    for m in load_micro(): Ms[m['doc']].append(m)
    out=[]; tm=[]
    for doc in DocBin().from_disk(ROOT/f'work/dev_{k}.spacy').get_docs(nlp.vocab):
        d=doc.user_data['id']; txt=doc.text; t0=time.perf_counter(); H=[]
        for r,(p,c) in RXC.items():
            for x in p.finditer(txt):
                if x.end()>x.start(): H.append((r,x.start(),x.end()))
        for r,a,b in syn(doc):
            b=min(b,len(doc)); H.append((r,doc[a].idx,doc[b-1].idx+len(doc[b-1])))
        tm.append(1000*(time.perf_counter()-t0))
        for r,a,b in set(H):
            s=txt[a:b]; cov=[m for m in Ms[d] if m['span'][0]<b and m['span'][1]>a]; fixed=targ=False; cc=''
            norm=lambda z:re.sub(r'\s+',' ',z.lower())
            for m in cov:
                if norm(s) not in norm(m['c']):
                    fixed=True; cc=cc or m['c']
                    cue=RXC[r][1] if r in RXC else re.compile(CUE.get(r,r"số ít|số nhiều|động từ|nguyên thể|chủ ngữ|đếm được|đi với|dùng|sau"),I)
                    ws=set(words(s)); q=set(w for z in quotes(m['why']) for w in words(z))
                    if cue.search(m['why']) and (r.startswith(('orth','lex.nonword','syn.linker','syn.comma','syn.frag')) or ws&q): targ=True; cc=m['c']+' ## '+m['why']
            out.append((r,d,a,b,s,txt[max(0,a-55):b+45].replace('\n',' '),bool(cov),fixed,targ,cc[:260]))
    return out,tm
if __name__=='__main__':
    with mp.Pool(6) as p: R=p.map(run,range(6))
    H=[h for r,_ in R for h in r]; tm=sorted(t for _,x in R for t in x)
    json.dump(H,open(ROOT/'work/hits_dev.json','w'),ensure_ascii=False)
    print('rule-only ms/essay p50 %.1f p95 %.1f'%(tm[len(tm)//2],tm[int(.95*len(tm))]))
    g=C.defaultdict(list)
    for h in H: g[h[0]].append(h)
    print('rule | hits docs doc% | in-edit% fixed% targeted%')
    for r,h in sorted(g.items(),key=lambda x:-len({y[1] for y in x[1]})):
        n=len(h);ds=len({y[1] for y in h}); print(f"{r:26}|{n:5}{ds:5} {100*ds/2284:5.1f} |{100*sum(y[6] for y in h)/n:4.0f}{100*sum(y[7] for y in h)/n:5.0f}{100*sum(y[8] for y in h)/n:5.0f}")
