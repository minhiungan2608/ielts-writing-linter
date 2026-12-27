"""Ca kiểm cho v0.2.0: gói rule Việt–Anh, từ lặp, câu dài, wall_of_text. Mọi câu đều tự viết."""
import pytest

from linter import lint_essay


def hits(text, rule, task="TASK_2"):
    return [i for i in lint_essay(text, task)["issues"] if i["rule_id"] == rule]


# ---------- gói rule giao thoa Việt–Anh & bẫy IELTS ----------
POSITIVE_V020 = [
    ("syn.double-conj", "Although public transport is affordable, but many drivers prefer cars.", "Although public transport is affordable,"),
    ("syn.double-conj", "Even though rent fell slightly, but young workers still struggle.", "Even though rent fell slightly,"),
    ("syn.because-so", "Because factories moved inland, so coastal towns lost revenue.", "Because factories moved inland,"),
    ("syn.because-so", "Since fuel taxes climbed sharply, so commuters switched to trains.", "Since fuel taxes climbed sharply,"),
    ("lex.repeat-again", "Speakers often repeat it again during long debates.", "repeat it"),
    ("lex.repeat-again", "Teams should collaborate together on municipal planning.", "collaborate"),
    ("lex.repeat-again", "Shops offered a free gift to new buyers.", "gift"),
    ("lex.more-and-more-comp", "Housing prices became more and more higher last decade.", "higher and higher"),
    ("lex.opinion-prep", "According to my opinion, libraries deserve steady funding.", "In my opinion"),
    ("lex.opinion-prep", "In my point of view, cycling lanes reduce traffic congestion.", "From my point of view"),
    ("lex.opinion-prep", "On my opinion, rural clinics need modern equipment.", "In my opinion"),
    ("lex.explain-person", "Tutors should explain me how the chart works.", "explain to me"),
    ("lex.explain-person", "Mentors spent hours explaining her why safety matters.", "explaining to her"),
    ("lex.cope-up", "Teenagers often struggle to cope up with exam stress.", "cope with"),
    ("lex.role-for", "Schools play a vital role for reducing youth crime.", "play a vital role in"),
    ("lex.lack-of-verb", "The district lacks of reliable railway links.", "lacks"),
    ("lex.lack-of-verb", "Older clinics are lacking of diagnostic scanners.", "lacking"),
    ("lex.comprise-of", "The curriculum comprises of four core modules.", "comprises"),
    ("lex.do-mistake", "Beginners frequently do a mistake on chart labels.", "make a mistake"),
    ("lex.do-mistake", "Candidates who did many mistakes lost marks.", "made many mistakes"),
    ("lex.marry-with", "Many graduates choose to marry with someone later in life.", "marry"),
    ("lex.marry-with", "Young adults often get married with partners from other cities.", "get married to"),
    ("lex.be-agree", "I am strongly agree with stricter noise limits.", "strongly agree"),
    ("lex.be-agree", "She is agree that parks improve urban wellbeing.", "agrees"),
    ("lex.modal-able", "Graduates will able to apply for remote posts.", "will be able to"),
    ("lex.modal-able", "Drivers can able to save fuel with electric vans.", "can"),
    ("lex.most-of-bare", "Most of people prefer short daily commutes.", "Most people"),
    ("lex.almost-bare", "Almost students rely on online journals today.", "Almost all students"),
    ("lex.too-much-plural", "Big cities suffer from too much cars on narrow streets.", "too many cars"),
    ("lex.avoid-enjoy-to", "Children should avoid to watch late-night broadcasts.", None),
    ("lex.avoid-enjoy-to", "Retirees enjoy to walk along river paths.", None),
    ("lex.pay-attention-prep", "Parents must pay more attention on daily nutrition.", "pay more attention to"),
    ("lex.impact-to", "Clean parks have a positive impact to mental health.", "have a positive impact on"),
    ("lex.adj-prep-trap", "Many teenagers are addicted with short mobile videos.", "addicted to"),
    ("lex.adj-prep-trap", "Consumers are not aware about hidden shipping costs.", "aware of"),
    ("lex.prefer-than", "Commuters often prefer cycling than driving in rush hour.", None),
    ("lex.reason-is-because", "The main reason people move abroad is because wages are higher.", "The main reason people move abroad is that"),
    ("lex.one-of-most", "Solar power is one of most reliable clean sources.", "one of the most"),
    ("lex.uncountable-s", "Readers need accurate advices and equipments.", "advice"),
    ("lex.uncountable-s", "Coastal towns face severe pollutions and homeworks.", "pollution"),
    ("syn.indefinite-sva", "Everyone are responsible for reducing household waste.", "Everyone is"),
    ("syn.indefinite-sva", "In modern offices, everybody have access to shared files.", "everybody has"),
    ("syn.there-have-has", "There have many reasons to invest in rail transit.", None),
    ("syn.there-have-has", "In rural areas, there has a shortage of clinics.", None),
]


@pytest.mark.parametrize("rule,text,suggestion", POSITIVE_V020)
def test_v020_rules_positive(rule, text, suggestion):
    found = hits(text, rule)
    assert found, f"{rule} không bắt: {text}"
    if suggestion is not None:
        assert suggestion in [h["suggestion"] for h in found]


NEGATIVE_V020 = [
    # cấu trúc kép giả: có vế giữa hoặc not only ... but also / so that / đảo ngữ
    "Although the method is slow, it produces steady gains, but only at small scale.",
    "Because land is scarce, builders favour tall blocks, so rents stay moderate.",
    "Although funding rose, schools needed not only laptops, but also training.",
    "Because the roof leaked, repairs began early, so that classes could resume.",
    # động từ / giới từ hợp lệ dễ gây báo oan
    "She is married with two children and runs a local clinic.",
    "Teachers explained her decision clearly to the whole panel.",
    "The council praised a lack of delays during bridge repairs.",
    "The village is comprised of three coastal hamlets.",
    "Museums play an important role for visitors and local artisans.",
    "Commuters prefer rail rather than road for long journeys.",
    "More and more older people remain active after retirement.",
    # there have/has been và trạng từ there làm phần chủ ngữ
    "There have been major improvements in municipal water supply.",
    "There has been a steady decline in coal output.",
    "Working there has a clear benefit for junior engineers.",
    # câu hỏi với everyone have
    "Does everyone have a valid pass before boarding?",
    "Should everybody have equal access to public archives?",
    # transports / staffs dùng làm động từ (không bị bắt oan)
    "The ferry transports thousands of commuters across the bay.",
]


@pytest.mark.parametrize("text", NEGATIVE_V020)
def test_v020_rules_negative(ids, text):
    assert ids(text) == set(), (text, ids(text))


def test_indefinite_sva_ignores_mandative_subjunctive(ids):
    assert "syn.indefinite-sva" not in ids("It is essential that everyone have clean drinking water.")


# ---------- diagnostics mới: repeated_words, long_sentences, wall_of_text ----------
def test_repeated_words_filters_stopwords_numbers_and_short_words():
    text = (
        "😀 Modern cities face important shifts because important roads carry important freight. "
        "Still, important planners review 2020 2020 2020 2020 and the the the the big big big big plans. "
        "People support people when people share public parks with people and people."
    )
    d = lint_essay(text)["diagnostics"]
    words = {r["word"]: r for r in d["repeated_words"]}
    assert list(words) == ["people", "important"]
    assert words["people"]["count"] == 5
    assert words["important"]["count"] == 4
    assert "because" not in words and "2020" not in words and "big" not in words
    for item in d["repeated_words"]:
        assert len(item["spans"]) == item["count"]
        for a, b in item["spans"]:
            assert text[a:b].lower() == item["word"]


def test_long_sentences_over_40_words():
    short_s = "Public buses save energy every day."
    long_s = " ".join(["urban"] * 42) + "."
    text = f"😀 {short_s} {long_s}"
    d = lint_essay(text)["diagnostics"]
    assert len(d["long_sentences"]) == 1
    item = d["long_sentences"][0]
    assert item["word_count"] == 42
    assert text[item["start_char"]:item["end_char"]] == long_s


def test_wall_of_text_diagnostic_triggers_on_long_paragraph_or_single_full_essay():
    long_para = ("Public transit lowers urban emissions. " * 32).strip()  # 160 từ trong 1 đoạn
    r1 = lint_essay(long_para, "TASK_2")
    assert r1["diagnostics"]["wall_of_text"] is True
    assert any(i["rule_id"] == "diag.wall-of-text" and i["severity"] == "info" and i["start_char"] == 0 for i in r1["issues"])

    # Bài Task 1 đủ 150 từ nhưng chia 3 đoạn gọn (~55 từ mỗi đoạn) -> không wall_of_text
    para = ("Solar output climbed steadily across coastal towns during the decade. " * 5).strip()
    split_essay = f"{para}\n\n{para}\n\n{para}"
    r2 = lint_essay(split_essay, "TASK_1")
    assert r2["diagnostics"]["word_count"] >= 150
    assert r2["diagnostics"]["wall_of_text"] is False
    assert not any(i["rule_id"] == "diag.wall-of-text" for i in r2["issues"])
