import pytest

from linter import lint_essay

POSITIVE = [
    ("lex.spelling", "The goverment should act.", "government"),
    ("lex.spelling", "This was adressed quickly.", "addressed"),
    ("lex.spelling", "It is neccessary to act.", "necessary"),
    ("lex.a-an", "It is a important issue.", "an important"),
    ("lex.a-an", "It is an useful tool.", "a useful"),
    ("lex.double-word", "It is one of the the main reasons.", "the"),
    ("lex.article-clash", "People in the their homes were safe.", "their"),
    ("lex.uncountable-s", "They need more informations about it.", "information"),
    ("lex.number-millions", "It reached 20 millions in 2010.", "20 million"),
    ("lex.fixed-phrase", "Despite of the cost, it is popular.", "Despite"),
    ("lex.follow-by", "Coal was first, following by gas.", "followed by"),
    ("lex.between-to", "It rose between 1990 to 2005.", "between 1990 and 2005"),
    ("lex.account-for", "Coal accounted 40% of the total.", None),
    ("lex.double-comparative", "The result was more better.", "better"),
    ("lex.then-than", "It was higher then before.", "higher than"),
    ("lex.its-possessive", "The city and it's population grew.", "its population"),
    ("lex.amount-plural", "The amount of people grew.", "number of people"),
    ("lex.misform", "There is alot of traffic.", "a lot"),
    ("lex.informal", "Many kids like sport.", "children"),
    ("lex.contraction", "They don't agree.", "do not"),
    ("lex.contraction", "It can’t work.", None),
    ("lex.opinion-double", "In my opinion, I think it is right.", "I think"),
    ("lex.redundant", "It is popular in urban cities.", "cities"),
    ("orth.space-punct", "It grew , then fell.", ","),
    ("orth.missing-space", "It grew,then fell.", None),
    ("orth.lower-i", "In general, i agree with this.", "I"),
    ("orth.proper-noun", "He speaks english well.", "English"),
    ("orth.sentence-case", "It is cheap. this helps people.", "This"),
    ("orth.decimal-comma", "It rose to 12,3% in 2010.", "12.3%"),
    ("orth.age-hyphen", "The 65 years old people were active.", "65-year-old "),
    ("syn.sva-noun", "The charts illustrates the trend.", "The charts illustrate"),
    ("syn.sva-pronoun", "This is popular because it have many benefits.", "it has"),
    ("syn.number-of-verb", "The number of visitors were high.", "The number of visitors was"),
    ("syn.there-be", "There is many reasons for this.", "There are many reasons"),
    ("syn.one-of", "One of the main reason is cost.", "One of the main reasons"),
    ("syn.det-noun", "These problem are serious.", "These problems"),
    ("syn.modal-base", "This can leads to stress.", "can lead"),
    ("syn.be-intransitive", "The accident was happened last year.", "happened"),
    ("syn.linker-comma", "It is cheap. However it is slow.", "However, it"),
    ("syn.linker-splice", "The city grew quickly, however, the village remained small.", "; however, the"),
    ("syn.linker-splice", "Cars are expensive, therefore they are rarely bought.", "; therefore, they"),
    ("syn.fragment", "Cars are popular. Because they are very cheap.", None),
]


@pytest.mark.parametrize("rule,text,suggestion", POSITIVE)
def test_positive(rule, text, suggestion):
    hits = [i for i in lint_essay(text)["issues"] if i["rule_id"] == rule]
    assert hits, f"{rule} không nổ"
    if suggestion is not None:
        assert suggestion in [h["suggestion"] for h in hits]


# Cấu trúc đúng, hay gặp ở bài band 7.5–8.5 và dễ bị bắt oan. Không rule nào được nổ.
NEGATIVE = [
    # however/therefore chêm giữa câu
    "This approach, however, has several drawbacks.",
    "The faster a town expands, therefore, the more teachers its schools must hire.",
    "Provided that the fees stay low, however, most parents will accept the new timetable.",
    "Sales were lowest in March; by June, however, there were almost three times as many buyers.",
    "Each of these habits saves a little water; practised daily, however, they cut bills noticeably.",
    "Where winters are mild, however, such heating is rarely worth the expense.",
    "In building, however, Australia led with the largest budget.",
    "For the simple repairs that fill a typical day, however, a small van is enough.",
    "The plan is costly; however, it is worth pursuing.",
    # hòa hợp chủ ngữ - động từ
    "The number of people who own cars has risen, and a number of cities are responding.",
    "Not only do children need guidance, but they also need freedom.",
    "Were this policy to be adopted, it would transform the city.",
    "It is essential that he have access to legal advice.",
    "Rewarding top results avoids the problem altogether.",
    "Brushing teeth becomes a habit at an early age.",
    "What matters most is the quality of teaching.",
    "Neither economics nor politics offers a simple answer.",
    "Patience need not mean accepting poor service.",
    "The change is gradual, and it need not eliminate existing jobs.",
    "The majority of respondents were satisfied, while the police were not.",
    "Each supplies what the other lacks.",
    "Let it be clear that the state should make it work.",
    # đảo ngữ, tỉnh lược, song hành
    "Since the soils are different, so must be the crops.",
    "Had governments acted sooner, the damage might have been avoided.",
    "Seldom has a technology spread so quickly.",
    "Some prefer cities; others, the countryside.",
    # to + danh từ/V-ing, động từ khuyết thiếu
    "What each student looks forward to is a stable career.",
    "The best that a tourist can do is to plan ahead.",
    "Many residents objected to being moved.",
    "This can cost far more than it should, and prices could then hit new highs.",
    # mạo từ theo âm
    "It took an hour to reach a university in a European city, which was an honest mistake.",
    "It is a one-off payment and a useful measure for an MBA student.",
    # từ vựng, giới từ
    "Millions of people moved, and 20 million tons of waste were recovered.",
    "The access to and the cost of care vary between regions.",
    "A wide range of foods and various fruits were on sale.",
    "In contrast to the previous decade, spending fell by 5%.",
    "He was then more than twenty years old.",
    "It is said that that book had had an influence.",
    # số liệu
    "The figure rose to 1,200 in 2010 and 12,300 in 2015, or 3.5% of the total.",
    "Spending rose from 1990 to 2005 and between 2006 and 2010.",
]


@pytest.mark.parametrize("text", NEGATIVE)
def test_negative_advanced_structures(ids, text):
    assert ids(text) == set()


UK_US = """colour color favourite favorite behaviour behavior labour labor neighbourhood neighborhood honour honor
organise organize organisation organization recognised recognized subsidises subsidizes colonises colonizes
advertized advertised industrialise industrialize urbanisation urbanization analyse analyze analysed analyzed
paralyse paralyze centre center theatre theater litre liter metre meter fibre fiber travelled traveled travelling
traveling traveller traveler labelled labeled modelling modeling cancelled canceled fulfil fulfill enrol enroll
enrolment enrollment skilful skillful defence defense offence offense licence license practise practice catalogue
catalog dialogue dialog programme program grey gray ageing aging judgement judgment aluminium aluminum mum mom
paediatric pediatric anaemia anemia learnt learned burnt burned whilst while amongst among towards toward
cheque check tyre tire storey story plough plow sceptical skeptical cosy cozy maths jewellery jewelry
instalment installment wilful willful orientated oriented tonne ton kerb curb
acknowledgement acknowledgment artefact artifact encyclopaedia encyclopedia manoeuvre maneuver
practiced practicing licensed archeological archeologist meager molded centered
centers theaters liters offenses defenses sulfur livable liveable benefitted
oestrogen estrogen speciality specialty mould mold smoulder smolder""".split()


@pytest.mark.parametrize("word", UK_US)
def test_uk_us_spelling_is_accepted(word):
    issues = lint_essay(f"People discussed the {word} at length.")["issues"]
    assert "lex.spelling" not in {i["rule_id"] for i in issues}


@pytest.mark.parametrize("word", "conching hulling outwits presenteeism telemedicine upskilling smartphones "
                                 "coworking microplastics glocalisation biofuels edtech".split())
def test_technical_words_are_accepted(ids, word):
    assert "lex.spelling" not in ids(f"The report covers {word} in detail.")
