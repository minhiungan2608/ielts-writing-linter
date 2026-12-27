"""Ca kiểm cho v0.1.2: tách từ điển SCOWL khỏi wordfreq, mở rộng reach-to, giải thích 3 cột động. Mọi câu đều tự viết."""
import pytest

from linter import lint_essay
from linter.spelling import IRREGULAR_PAST, dictionary


def hits(text, rule):
    return [i for i in lint_essay(text)["issues"] if i["rule_id"] == rule]


# ---------- chính tả: không bị wordfreq hay tiền tố che lấp ----------
@pytest.mark.parametrize("wrong,right", [
    ("recieve", "receive"),
    ("recieved", "received"),
    ("recieving", "receiving"),
    ("definately", "definitely"),
    ("seperate", "separate"),
    ("occured", "occurred"),
    ("untill", "until"),
    ("thier", "their"),
    ("recomend", "recommend"),
    ("prefered", "preferred"),
    ("refering", "referring"),
    ("unneccessary", "unnecessary"),
    ("precentage", "percentage"),
    ("restuarants", "restaurants"),
    ("responsibilty", "responsibility"),
    ("overrall", "overall"),
])
def test_common_and_prefixed_misspellings_are_caught(wrong, right):
    i, = hits(f"Students should check {wrong} carefully.", "lex.spelling")
    assert i["suggestion"] == right and i["auto_fix"] is True


@pytest.mark.parametrize("word", [
    "aluminum", "specialty", "whiskey", "gray", "fulfill", "enroll", "enrollment", "skillful",
    "skeptical", "cozy", "jewelry", "installment", "willful", "acknowledgment", "artifact",
    "pajamas", "mustache", "donut",
    "naïve", "résumé", "façade", "cliché", "café",
    "repost", "reposted", "microplastics", "overconsumption", "reoffending", "intergenerational",
])
def test_valid_us_accented_and_productive_prefixed_words_pass(ids, word):
    assert "lex.spelling" not in ids(f"The article mentions {word} several times.")


def test_lowercase_proper_nouns_are_not_misflagged_as_spelling():
    # germany và india phải do orth.proper-noun bắt viết hoa, không bị lex.spelling sửa thành german/indie
    for country, cap in (("germany", "Germany"), ("india", "India")):
        issues = [i for i in lint_essay(f"Public transit in {country} is reliable.")["issues"] if i["end_char"]]
        assert [(i["rule_id"], i["suggestion"]) for i in issues] == [("orth.proper-noun", cap)]
    # danh từ riêng ngoài danh sách orth.proper-noun cũng không bị lex.spelling đoán bừa thành từ khác
    assert not hits("Tourists visited spain and paris last winter.", "lex.spelling")


# ---------- lex.reach-to ----------
@pytest.mark.parametrize("text,fix", [
    ("The campaign is reaching to millions of workers.", "reaching"),
    ("This scheme could reach to thousands of households.", "reach"),
    ("Spending reached to billions of dollars.", "reached"),
    ("The message reached to hundreds of pupils.", "reached"),
    ("Sales reached to more than 40%.", "reached"),
    ("Prices reached at over £50.", "reached"),
    ("Costs reached to a million pounds.", "reached"),
    ("The share reached to a record rate of 65%.", "reached"),
    ("Unemployment reached to high levels.", "reached"),
    ("Production reached to an all-time high of 90 units.", "reached"),
    ("Both sides reached to a compromise.", "reached"),
    ("Demand reached to peak in autumn.", "reached"),
    ("The index reached to the top of the table.", "reached"),
])
def test_reach_to_extended_positive(text, fix):
    i, = hits(text, "lex.reach-to")
    assert i["suggestion"] == fix and i["auto_fix"] is True


@pytest.mark.parametrize("text", [
    "Charities reach out to millions of workers every year.",
    "The path continues, reaching to the pier.",
    "She reached to the top shelf for a jar.",
    "He reached to a high branch in the garden.",
    "The child reached to the bottom drawer.",
    "Staff can be reached at any hour.",
    "Managers can be reached at the main number.",
    "The output that factories reached at their height exceeded forecasts.",
    "Clean water is within reach at reasonable cost.",
    "It peaked a reach at approximately 20%.",
])
def test_reach_to_extended_negative(ids, text):
    assert "lex.reach-to" not in ids(text)


# ---------- lex.irregular-past: giải thích 3 cột động ----------
@pytest.mark.parametrize("text,fix,forms", [
    ("They maked a clear plan.", "made", "make, made, made"),
    ("Prices rised quickly.", "rose", "rise, rose, risen"),
    ("Prices have rised quickly.", "risen", "rise, rose, risen"),
    ("She choosed the cheaper route.", "chose", "choose, chose, chosen"),
    ("He cutted the paper carefully.", "cut", "cut, cut, cut"),
    ("They swimmed across the lake.", "swam", "swim, swam, swum"),
    ("The council rised the tax.", None, "rise, rose, risen"),
])
def test_irregular_past_dynamic_explanation(text, fix, forms):
    i, = hits(text, "lex.irregular-past")
    assert i["suggestion"] == fix
    assert i["explanation_vi"] == f"Động từ này bất quy tắc, không thêm -ed: {forms}."


def test_every_irregular_entry_has_three_valid_columns():
    words = dictionary()
    for wrong, triple in IRREGULAR_PAST.items():
        assert len(triple) == 3, (wrong, triple)
        assert all(w in words for w in triple), (wrong, triple)
