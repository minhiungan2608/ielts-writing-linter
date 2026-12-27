"""Ca kiểm cho v0.1.1. Mọi câu đều tự viết."""
import pytest

from linter import lint_essay
from linter.spelling import BLOCKED, IRREGULAR_PAST, dictionary, ranked_candidates, suggest


def hits(text, rule):
    return [i for i in lint_essay(text)["issues"] if i["rule_id"] == rule]


# ---------- gợi ý chính tả ----------
@pytest.mark.parametrize("wrong,right", [
    ("goverment", "government"), ("enviroment", "environment"), ("neccessary", "necessary"), ("seperate", "separate"),
    ("becuase", "because"), ("recieve", "receive"), ("definitly", "definitely"), ("begining", "beginning"),
    ("studing", "studying"), ("transfered", "transferred"), ("morever", "moreover"), ("platue", "plateau"),
])
def test_clear_misspelling_has_one_confident_fix(wrong, right):
    best, ranked = suggest(wrong)
    assert best == right == ranked[0]


@pytest.mark.parametrize("wrong,wanted", [
    ("sligh", "slight"), ("rasing", "raising"), ("definit", "definite"), ("whant", "want"), ("primarly", "primarily"),
    ("depts", "debts"), ("learnes", "learns"), ("partical", "practical"), ("happed", "happened"),
])
def test_ambiguous_misspelling_only_lists_candidates(wrong, wanted):
    best, ranked = suggest(wrong)
    assert best is None
    assert wanted in ranked and 2 <= len(ranked) <= 5


def test_ambiguous_spelling_issue_is_not_auto_fixable():
    i, = hits("Prices are rasing in many towns.", "lex.spelling")
    assert i["suggestion"] is None and i["auto_fix"] is False and "raising" in i["suggestions"]


def test_candidates_are_sorted_and_never_offensive():
    for w in ("swith", "middld", "clas", "sixy", "canel", "asser", "grapo"):
        ranked = ranked_candidates(w)
        assert [s for _, s in ranked] == sorted((s for _, s in ranked), reverse=True)
        assert not any(BLOCKED.search(c) for c, _ in ranked)


@pytest.mark.parametrize("word", "class glass pass grape therapist canal coarse sparse title document cocktail".split())
def test_blocklist_does_not_hide_ordinary_words(word):
    assert not BLOCKED.search(word)


# ---------- động từ bất quy tắc ----------
@pytest.mark.parametrize("text,fix", [
    ("The price of tea rised in 2005.", "rose"),
    ("The figure has rised since May.", "risen"),
    ("They choosed a different school.", "chose"),
    ("She has choosed a career in law.", "chosen"),
    ("The farm selled its land.", "sold"),
    ("The tickets were selled online.", "sold"),
    ("The team builded a bridge.", "built"),
    ("He teached at a small college.", "taught"),
    ("Families spended less on food.", "spent"),
    ("The company has growed quickly.", "grown"),
    ("The report was writed by two students.", "written"),
    ("Teached skills fade quickly without practice.", "Taught"),
])
def test_irregular_past(text, fix):
    i, = hits(text, "lex.irregular-past")
    assert i["suggestion"] == fix and i["auto_fix"]
    assert not hits(text, "lex.spelling")


@pytest.mark.parametrize("text", ["Taxes were rised last year.", "The council rised the tax on fuel.", "They did not choosed it."])
def test_irregular_past_without_safe_fix(text):
    i, = hits(text, "lex.irregular-past")
    assert i["suggestion"] is None and i["suggestions"]


@pytest.mark.parametrize("word", "forecasted broadcasted strived costed hanged leaded shined showed proved learned dreamed "
                                 "leaped wedded knitted seeded founded grounded".split())
def test_accepted_regular_forms_are_not_flagged(word):
    assert word not in IRREGULAR_PAST


def test_irregular_table_targets_are_real_words():
    assert all(w in dictionary() for pair in IRREGULAR_PAST.values() for w in pair)


# ---------- affect / effect ----------
@pytest.mark.parametrize("text,fix", [
    ("Noise affects on sleep.", "affects"),
    ("Pollution can affect on health.", "affect"),
    ("Noise affected on the pupils.", "affected"),
    ("It has a negative affect on children.", "effect on"),
    ("Its affect on the economy is clear.", "effect on"),
    ("The affects on wildlife are severe.", "effects on"),
])
def test_affect_effect(text, fix):
    i, = hits(text, "lex.affect-effect")
    assert i["suggestion"] == fix


@pytest.mark.parametrize("text", [
    "Diet has an effect on health.", "Noise affects sleep.", "This affects to a large extent the way people live.",
    "Aid was sent to the communities affected to help them recover.",
])
def test_affect_effect_negative(ids, text):
    assert "lex.affect-effect" not in ids(text)


# ---------- reach to ----------
@pytest.mark.parametrize("text", ["Sales reached to 40% in 2010.", "The figure reached at a peak of 90.", "It rose, reaching to about 300 units."])
def test_reach_to(text):
    i, = hits(text, "lex.reach-to")
    assert i["suggestion"].lower().startswith("reach") and " " not in i["suggestion"]


@pytest.mark.parametrize("text", [
    "The path continues, reaching to the pier.", "Sales reached 40% in 2010.", "She reached to the shelf for a book.",
])
def test_reach_to_negative(ids, text):
    assert "lex.reach-to" not in ids(text)


# ---------- đại từ sở hữu ----------
@pytest.mark.parametrize("text", [
    "Their houses are small, but ours are large.", "Your plan is costly, and mine is cheap.",
    "Our results were poor, while theirs are excellent.", "Her ideas are bold; his are safer.",
    "If the seats are free, yours are near the door.",
])
def test_possessive_pronoun_takes_either_number(ids, text):
    assert "syn.sva-noun" not in ids(text)


def test_plural_determiner_fixes_the_noun():
    i, = hits("Both option have clear benefits.", "syn.sva-noun")
    assert i["suggestion"] == "Both options have"


# ---------- viết tắt ----------
@pytest.mark.parametrize("text", [
    "They sell bread, milk, etc. and deliver it daily.", "Some fruits, e.g. apples and pears, are cheap.",
    "The main staple, i.e. rice, is grown locally.", "It was run by Dr. smith and a colleague.",
    "The office of Mr. brown is on the left.", "It weighs approx. two tonnes in total.",
])
def test_abbreviation_does_not_end_a_sentence(ids, text):
    assert "orth.sentence-case" not in ids(text)


@pytest.mark.parametrize("text", ["The bus is late. people wait for hours.", "Is it fair? many people doubt it."])
def test_sentence_case_still_fires(ids, text):
    assert "orth.sentence-case" in ids(text)


# ---------- fragment ----------
@pytest.mark.parametrize("text", [
    "Because of this policy many families can save money.",
    "Although it is cheap many people avoid it.",
    "While in Japan the figure fell sharply.",
])
def test_full_sentence_missing_comma_is_not_a_fragment(ids, text):
    assert "syn.fragment" not in ids(text)


@pytest.mark.parametrize("text", [
    "Trains are popular. Because they are fast.", "Cities are growing. Whereas villages are shrinking.",
    "Many people drive. Although the bus is cheaper.",
])
def test_real_fragment(ids, text):
    assert "syn.fragment" in ids(text)


# ---------- modal ----------
@pytest.mark.parametrize("text", [
    "I should go, shouldn't I?", "They can help, can't they?", "We could wait, couldn't we?", "Why should I?",
    "The most that anyone can do is wait.",
])
def test_question_tag_is_not_a_modal_error(ids, text):
    assert "syn.modal-base" not in ids(text)


@pytest.mark.parametrize("text,fix", [
    ("It can causes harm.", "can cause"), ("They did not went home.", "did not go"), ("He wants to became a nurse.", "to become"),
])
def test_modal_base(text, fix):
    i, = hits(text, "syn.modal-base")
    assert i["suggestion"] == fix


# ---------- mức độ, câu chữ ----------
def test_table_chart_is_a_warning():
    i, = hits("The table chart compares four cities.", "lex.table-chart")
    assert (i["severity"], i["suggestion"], i["auto_fix"]) == ("warn", "table", False)


def test_in_another_words():
    i, = hits("In another words, the plan failed.", "syn.det-noun")
    assert i["suggestion"] == "other words"
