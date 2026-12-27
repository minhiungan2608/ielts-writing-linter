"""Matcher cú pháp (spaCy) và diagnostic. Mỗi hàm sinh (start_char, end_char, suggestion).

Nguyên tắc: cây cú pháp mơ hồ thì bỏ qua. Bỏ sót chấp nhận được, báo oan thì không."""
import re
from collections import Counter

from . import diagnostics
from .spelling import IRREGULAR_PAST, is_misspelled, is_valid, suggest as suggest_spelling, zipf
from .suggest import match_case

MATCHERS, DIAGNOSTICS = {}, {}
FINITE = ("VBZ", "VBP", "VBD", "MD")
SUBJ = ("nsubj", "nsubjpass")
SUBJ_X = SUBJ + ("expl",)
SUBORDINATORS = frozenset(
    "if when while as although though because since whereas once after before unless whether until despite "
    "provided providing given".split())
LINKERS = frozenset("however therefore moreover furthermore nevertheless consequently thus hence".split())
PRONOUNS = frozenset("i you he she it we they this that these those there".split())
SAME_PAST = frozenset("put set cut hit cost let spread read hurt".split())
COLLECTIVE = frozenset(
    "majority number percentage proportion people police data media half rest lot staff government family percent % team "
    "press crew committee couple pair group class audience company community council management army public youth "
    "third quarter minority none variety range".split())
INVARIANT = frozenset(
    "aircraft news series species means fish sheep politics physics robotics economics mathematics statistics "
    "gymnastics athletics sports genetics ethics logistics".split())
SVA_SKIP = COLLECTIVE | INVARIANT | frozenset(
    "two other years months days hours times need what gains forces buying".split())
COUNT_NOUNS = frozenset(
    "type kind reason purpose country factor area method problem city level sector period resource number worker diagram "
    "road place way group category advantage disadvantage benefit activity person student product change issue skill job "
    "year thing example company service sport source region device trend side mother house event animal idea".split())
ONE_OF_NOUNS = COUNT_NOUNS | frozenset(
    "cause solution feature aspect drawback approach effect impact concern topic".split())
POSSESSIVE_PRONOUNS = frozenset("mine yours ours theirs his hers".split())
PLURAL_DET = frozenset("both several many these those various numerous all few two three four five six".split())
TO_PLURAL_VERB = {"is": "are", "was": "were", "has": "have", "does": "do", "goes": "go"}
TO_SINGULAR_VERB = {"are": "is", "were": "was", "have": "has", "do": "does", "go": "goes"}


class Context:
    def __init__(self, doc, text, stats):
        self.doc, self.text, self.stats = doc, text, stats

    def tok(self, i):
        return self.doc[i] if 0 <= i < len(self.doc) else None

    def low(self, i):
        t = self.tok(i)
        return t.lower_ if t is not None else ""

    def span(self, a, b, suggestion=None):
        """Span token [a, b) -> offset ký tự."""
        end = self.doc[b - 1]
        return self.doc[a].idx, end.idx + len(end), suggestion

    def slice(self, a, b):
        s, e, _ = self.span(a, b)
        return self.text[s:e]


def matcher(f):
    MATCHERS[f.__name__] = f
    return f


def diagnostic(f):
    DIAGNOSTICS[f.__name__] = f
    return f


def plural_noun(w):
    if w.lower() == "person":
        return "people"
    if w.endswith("y") and w[-2:-1] not in "aeiou":
        return w[:-1] + "ies"
    return w + ("es" if w.endswith(("s", "x", "ch", "sh")) else "s")


def singular_verb(v):
    low = v.lower()
    if low in TO_SINGULAR_VERB:
        return TO_SINGULAR_VERB[low]
    if low.endswith("y") and low[-2:-1] not in "aeiou":
        return low[:-1] + "ies"
    return low + ("es" if low.endswith(("s", "x", "ch", "sh", "o")) else "s")


def plural_verb(tok):
    return TO_PLURAL_VERB.get(tok.lower_, tok.lemma_.lower())


def _skip_adverbs(ctx, i, allowed=None):
    while (t := ctx.tok(i)) is not None and (t.lower_ in allowed if allowed else t.tag_ == "RB"):
        i += 1
    return i


# ---------- chính tả ----------
@matcher
def spelling(ctx, min_len, cand_zipf, proper_zipf=2.8):
    for t in ctx.doc:
        if t.is_lower and t.is_alpha and len(t) >= min_len and is_misspelled(t.lower_, cand_zipf, proper_zipf):
            best, ranked = suggest_spelling(t.lower_)
            yield *ctx.span(t.i, t.i + 1, best), ranked


BE = ("am", "is", "are", "was", "were", "be", "been", "being")
HAVE = ("have", "has", "had", "having", "'ve", "’ve")
GET = ("get", "gets", "got", "getting")
NO_PASSIVE = ("falled", "comed", "goed", "arised", "becomed", "sitted", "standed", "sleeped")


@matcher
def irregular_past(ctx):
    for t in ctx.doc:
        if t.lower_ not in IRREGULAR_PAST:
            continue
        base, past, participle = IRREGULAR_PAST[t.lower_]
        i = t.i - 1
        while i >= 0 and (ctx.doc[i].tag_ == "RB" or ctx.low(i) in ("not", "n't", "n’t")):
            i -= 1
        prev, nxt = ctx.tok(i), ctx.tok(t.i + 1)
        before = prev.lower_ if prev is not None else ""
        options = list(dict.fromkeys((past, participle)))
        if before in HAVE + GET:
            fix = participle
        elif before in BE:
            fix = participle
            if t.lower_ in ("rised", "rosed"):  # "was rised": rose hoặc was raised
                fix, options = None, ["raised", "rose"]
            elif t.lower_ in NO_PASSIVE:
                fix = None
        elif t.lower_ == "rised" and nxt is not None and nxt.pos_ in ("DET", "NOUN", "ADJ", "PRON", "PROPN"):
            fix, options = None, ["raised", "rose"]  # có tân ngữ thì cần raise
        elif prev is not None and (prev.tag_ == "MD" or before in ("to", "did", "do", "does")):
            fix = None
        elif nxt is not None and (nxt.lower_ == "by" and prev is not None and prev.pos_ == "NOUN"
                                  or nxt.pos_ == "NOUN" and prev is not None and prev.pos_ == "DET"):
            fix, options = (past, options) if past == participle else (None, options)
        else:
            fix = past
        if fix:
            options.sort(key=lambda o: o != fix)
        why = f"Động từ này bất quy tắc, không thêm -ed: {base}, {past}, {participle}."
        yield *ctx.span(t.i, t.i + 1, match_case(t.text, fix) if fix else None), [match_case(t.text, o) for o in options], why


# ---------- affect / effect ----------
@matcher
def affect_on(ctx):
    """Động từ affect không đi với on/to; sau mạo từ, sở hữu, tính từ thì cần danh từ effect."""
    for t in ctx.doc[:-1]:
        low, prep = t.lower_, ctx.low(t.i + 1)
        if low not in ("affect", "affects", "affected", "affecting") or prep not in ("on", "to", "upon"):
            continue
        prev = ctx.tok(t.i - 1)
        before = prev.lower_ if prev is not None else ""
        nounish = prev is not None and low in ("affect", "affects") and (
            before in ("a", "an", "the", "no", "any", "some", "its", "their", "his", "her", "our", "my", "your", "whose", "side",
                       "have", "has", "had", "having", "of", "'s", "’s")
            or prev.pos_ == "ADJ" and prev.lower_[-2:] != "ly")
        if nounish:
            if prep == "to":
                prep = "on"
            yield ctx.span(t.i, t.i + 2, match_case(t.text, low.replace("affect", "effect")) + " " + prep)
        elif low == "affected":
            if prep == "to" and ctx.doc[t.i + 2:t.i + 3] and ctx.doc[t.i + 2].tag_ == "VB":  # "those affected to help them"
                continue
            i = t.i - 1
            while i >= 0 and ctx.doc[i].tag_ == "RB":
                i -= 1
            # "is affected to/on": cần by hoặc đổi sang chủ động -> không đoán
            active = ctx.low(i) in HAVE or ctx.doc[i].tag_ in ("NN", "NNS", "PRP", "NNP") if i >= 0 else False
            if prep == "to" and not active and ctx.low(i) not in BE:
                continue
            yield ctx.span(t.i, t.i + 2, t.text if active else None)
        elif prep == "to" and ctx.low(t.i + 2) in ("a", "the") and ctx.low(t.i + 3) in ("degree", "extent", "large", "great", "lesser", "greater"):
            continue
        else:
            yield ctx.span(t.i, t.i + 2, t.text)


# ---------- hòa hợp số ----------
@matcher
def sva_noun(ctx):
    doc = ctx.doc
    for x in doc[:-1]:
        v = doc[x.i + 1]
        if x.dep_ not in SUBJ or x.tag_ not in ("NN", "NNS") or v.tag_ not in ("VBZ", "VBP"):
            continue
        if not (v == x.head or v.head == x.head and v.dep_ in ("aux", "auxpass")):
            continue
        if x.lower_ in POSSESSIVE_PRONOUNS or x.sent[0].lower_ in ("whether", "what", "how", "why", "who"):
            continue  # "ours is/are" đều đúng; câu mở bằng mệnh đề danh từ có chủ ngữ là cả mệnh đề
        if x.lower_ in SVA_SKIP or v.lower_.startswith(("'", "’")) or zipf(x.lower_) < 3.5:
            continue
        if v.lower_ == "need" and ctx.low(x.i + 2) in ("not", "n't", "n’t"):  # "Caution need not"
            continue
        start = x.left_edge.i
        sub, before = doc[start:x.i + 1], ctx.tok(start - 1)
        if before is not None and before.pos_ not in ("PUNCT", "SPACE", "CCONJ") and before.lower_ not in (
                "because", "although", "while", "when", "whereas", "that"):
            continue
        # "A and Bs are": chủ ngữ ghép
        if before is not None and before.pos_ == "CCONJ" and start > 1 and doc[start - 2].pos_ in ("NOUN", "PROPN", "ADJ"):
            continue
        if any(c.dep_ in ("conj", "cc") for c in x.children):
            continue
        if any(y.tag_ in ("WP", "WDT", "VBG") or y.text in ("-", "%") or y.lower_ in ("and", "or", ",")
               or y.pos_ not in ("DET", "ADJ", "NOUN", "PRON", "PART", "NUM", "PROPN") for y in sub):
            continue
        if len(sub) > 1 and sub[0].lower_.endswith("ing"):  # "Brushing teeth becomes"
            continue
        if len(sub) == 1 and x.tag_ == "NNS" and x.is_title:  # tên hạng mục: "Services is projected"
            continue
        if x.tag_ == "NNS" and v.tag_ == "VBZ":
            fix = plural_verb(v)
        elif x.tag_ == "NN" and v.tag_ == "VBP" and v.lower_ in (
                "are", "have", "do", "make", "help", "become", "need", "cause", "lead", "show", "bring", "give",
                "take", "play", "remain", "provide"):
            if any(y.lower_ in PLURAL_DET for y in sub[:-1]):  # "Both opinion have" -> "Both opinions have"
                yield ctx.span(start, x.i + 2, f"{ctx.slice(start, x.i)} {plural_noun(x.text)} {v.text}"
                               if "all" not in {y.lower_ for y in sub[:-1]}
                               and zipf(plural_noun(x.lower_)) >= 3 else None)
                continue
            fix = singular_verb(v.text)
        else:
            continue
        yield ctx.span(start, x.i + 2, ctx.slice(start, x.i + 1) + " " + fix)


@matcher
def sva_pron(ctx):
    doc = ctx.doc
    for x in doc[:-1]:
        v, p = doc[x.i + 1], ctx.tok(x.i - 1)
        if x.dep_ not in SUBJ or not (p is None or p.pos_ in ("PUNCT", "SPACE", "CCONJ") or p.lower_ in (
                "because", "although", "while", "when", "since", "as", "that")):
            continue
        if x.lower_ in ("they", "these", "those", "people") and v.lower_ in (
                "is", "was", "has", "does", "goes", "makes", "needs"):
            yield ctx.span(x.i, x.i + 2, f"{x.text} {plural_verb(v)}")
        elif x.lower_ in ("it", "he", "she", "this", "everyone", "everybody") and v.lower_ in (
                "are", "were", "have", "do", "make", "help", "need", "cause", "lead", "show", "bring", "give", "take", "seem"):
            if ctx.low(x.i + 2) in ("not", "n't", "n’t") and v.lower_ == "need":  # "it need not"
                continue
            # giả định thức, cầu khiến, đảo ngữ
            if any(y.lower_ in ("if", "wish", "though", "let", "make", "does", "did", "would", "suggest", "recommend", "do",
                                 "demand", "insist", "require", "essential", "important", "vital", "crucial", "necessary",
                                 "imperative")
                   and y.i != v.i for y in x.sent):
                continue
            yield ctx.span(x.i, x.i + 2, f"{x.text} {singular_verb(v.text)}")


@matcher
def number_of(ctx):
    doc = ctx.doc
    for x in doc[1:-1]:
        if x.lower_ != "number" or ctx.low(x.i - 1) != "the" or ctx.low(x.i + 1) != "of" or x.dep_ not in SUBJ:
            continue
        bad = ("are", "were", "have")
        v = x.head if x.head.lower_ in bad else next(
            (c for c in x.head.children if c.dep_ in ("aux", "auxpass") and c.lower_ in bad), None)
        if v is None or not 0 < v.i - x.i < 9 or any(c.dep_ == "conj" for c in x.children):
            continue
        if any(y.lower_ in ("who", "that", "which") for y in doc[x.i:v.i]):
            continue
        yield ctx.span(x.i - 1, v.i + 1, ctx.slice(x.i - 1, v.i) + " " + TO_SINGULAR_VERB[v.lower_])


@matcher
def there_be(ctx):
    doc, many = ctx.doc, ("many", "several", "some")
    for x in doc:
        if x.lower_ != "there" or x.i + 3 >= len(doc):
            continue
        be, m = doc[x.i + 1], doc[x.i + 2]
        if be.lower_ in ("is", "was"):
            if m.lower_ in many + ("two", "three", "four", "five", "various", "numerous", "few") or (
                    m.lower_ == "also" and doc[x.i + 3].lower_ in many):
                for j in range(x.i + 3, min(x.i + 6, len(doc))):
                    if doc[j].tag_ == "NNS":
                        rest = ctx.slice(x.i + 2, j + 1)
                        yield ctx.span(x.i, j + 1, f"{x.text} {TO_PLURAL_VERB[be.lower_]} {rest}")
                        break
                    if doc[j].pos_ not in ("ADJ", "NUM", "ADV"):
                        break
        elif be.lower_ in ("are", "were") and m.lower_ in ("a", "an", "another") and x.i + 4 < len(doc):
            a, b = doc[x.i + 3], doc[x.i + 4]
            singular = (a.tag_ == "NN" and b.lower_ != "of" and b.pos_ != "NOUN") or (
                a.tag_ == "JJ" and b.tag_ == "NN" and ctx.low(x.i + 5) != "of")
            if singular and a.lower_ not in ("few", "number", "lot", "couple", "great", "good", "dozen", "hundred",
                                             "thousand", "million"):
                yield ctx.span(x.i, x.i + 4, f"{x.text} {TO_SINGULAR_VERB[be.lower_]} {ctx.slice(x.i + 2, x.i + 4)}")


@matcher
def one_of(ctx):
    doc = ctx.doc
    for x in doc[1:-2]:
        if x.lower_ != "of" or ctx.low(x.i - 1) != "one" or ctx.low(x.i + 1) not in (
                "the", "my", "their", "our", "these", "those", "its", "his"):
            continue
        j = x.i + 2
        while j < len(doc) - 1 and doc[j].tag_ in ("JJ", "JJS", "RBS", "RB"):
            j += 1
        if j + 1 < len(doc) and doc[j].tag_ == "NN" and doc[j].lower_ in ONE_OF_NOUNS and doc[j + 1].pos_ in (
                "VERB", "AUX", "ADP", "PUNCT", "PRON", "SCONJ"):
            yield ctx.span(x.i - 1, j + 1, ctx.slice(x.i - 1, j) + " " + plural_noun(doc[j].text))


@matcher
def det_noun(ctx):
    doc = ctx.doc
    numerals = ("two", "three", "four", "five", "six")
    for x in doc[:-2]:
        n, m, prev = doc[x.i + 1], doc[x.i + 2], ctx.low(x.i - 1)
        low = x.lower_
        if n.tag_ == "NN" and n.lower_ in COUNT_NOUNS and m.text not in ("-", "–") and m.pos_ in (
                "VERB", "AUX", "ADP", "PUNCT", "CCONJ", "SCONJ"):
            plural_det = low in ("many", "several", "various", "numerous", "these", "those", "few") + numerals or (
                low == "different" and prev and prev not in (
                    "a", "an", "the", "any", "no", "one", "every", "each", "another", "this", "completely", "very"))
            if plural_det and not (prev in ("a", "the") and low in numerals) and n.lower_ != "year":
                yield ctx.span(x.i, x.i + 2, f"{x.text} {plural_noun(n.text)}")
        elif x.is_lower and low in ("each", "every", "another", "a") and n.tag_ == "NNS":
            if n.lower_ in INVARIANT or n.lower_ in (
                    "people", "few", "thousands", "headquarters", "crossroads", "hundreds", "lots", "days", "percents", "%",
                    "others", "goods", "gas"):
                continue
            if m.text in ("'s", "’s", "'", "’", "-") or m.tag_ in ("NN", "NNS") or zipf(n.lower_) <= 3:
                continue
            if low == "a" and prev in ("group", "country", "company", "school", "class"):  # nhãn "country A"
                continue
            # each/another làm đại từ chủ ngữ: "since each supplies what..."
            if low in ("each", "another") and (prev in SUBORDINATORS or prev in ("that", "which", "and", "but")
                                               or m.pos_ in ("DET", "PRON")):
                continue
            if low == "another" and n.lower_ == "words" and prev == "in":
                yield ctx.span(x.i, x.i + 2, "other words")
                continue
            singular = n.lemma_ if n.lemma_ != n.lower_ else None
            yield ctx.span(x.i, x.i + 2, f"{x.text} {singular}" if singular else None)


# ---------- dạng động từ ----------
@matcher
def modal_base(ctx):
    doc = ctx.doc
    for x in doc[:-2]:
        n, prev = doc[x.i + 1], ctx.tok(x.i - 1)
        j = None
        if x.tag_ == "MD" and x.lower_ not in ("'d", "’d", "need") and x.text != "May" and not (
                prev is not None and prev.pos_ in ("ADJ", "DET", "NUM")) or (
                x.lower_ in ("do", "does", "did") and n.lower_ in ("not", "n't", "n’t")):
            j = _skip_adverbs(ctx, x.i + 1)
            if j - x.i > 2:
                continue
        elif x.lower_ == "to" and x.tag_ == "TO":
            j = x.i + 1
        v = ctx.tok(j) if j is not None else None
        # "is/was" sau to/can thường là vị ngữ của mệnh đề ngoài: "a club she looks forward to is..."
        if v is None or v.tag_ not in ("VBZ", "VBD") or v.pos_ not in ("VERB", "AUX") or v.lower_ in SAME_PAST | {"is", "was"}:
            continue
        # tag question và mảnh dấu câu ("shouldn't I??-"), từ gõ sai bị gán nhãn nhầm
        base = "possess" if v.lower_ == "posses" else v.lemma_.lower()
        if not v.is_alpha or len(v) < 3 or base == v.lower_ or v.lower_ in PRONOUNS or not is_valid(v.lower_):
            continue
        head = ctx.slice(x.i, j)
        if v.lower_ == "fell":  # sau can, "fell" có thể là gõ nhầm của feel
            yield *ctx.span(x.i, j + 1), [head + " feel", head + " fall"]
            continue
        yield ctx.span(x.i, j + 1, f"{head} {base}")


@matcher
def be_intrans(ctx):
    doc = ctx.doc
    always = ("happened", "occurred", "appeared", "disappeared", "remained", "existed", "belong", "belonged", "consist",
              "consisted", "depend", "happen", "occur", "remain", "become")
    for x in doc[:-2]:
        if x.lower_ not in ("is", "are", "was", "were", "be", "been"):
            continue
        j = _skip_adverbs(ctx, x.i + 1, ("also", "still", "not", "mainly", "sharply"))
        v = ctx.low(j)
        if not (v in always or v in ("rose", "fell") and ctx.low(j + 1) in ("to", "by", "from", "of", "over", "up")
                and ctx.low(x.i - 1) != "there"):
            continue
        middle = [t.text for t in doc[x.i + 1:j]]
        base = {"happened": "happen", "occurred": "occur", "rose": "rise", "fell": "fall"}.get(
            v, v[:-2] if v.endswith("ed") else v)
        past = {"become": "became", "occur": "occurred", "rise": "rose", "fall": "fell"}.get(base, base + "ed")
        fix = {"is": singular_verb(base), "are": base, "was": past, "were": past, "be": base}.get(x.lower_)
        yield ctx.span(x.i, j + 1, " ".join(middle + [fix]) if fix and "not" not in middle else None)


# ---------- nối câu ----------
def _independent_clause(tokens):
    """Có chủ ngữ + động từ chia thì ở mệnh đề chính (không nằm trong mệnh đề phụ/quan hệ)?"""
    ids = {t.i for t in tokens}
    if any(t.lower_ in SUBORDINATORS for t in tokens):
        return False
    for s in tokens:
        if s.dep_ not in SUBJ_X or s.tag_ in ("WDT", "WP"):
            continue
        v = s.head
        if v.i not in ids or v.dep_ in ("relcl", "acl", "advcl", "pcomp", "csubj", "csubjpass"):
            continue
        if v.tag_ in FINITE or any(c.dep_ in ("aux", "auxpass") and c.tag_ in FINITE and c.i in ids for c in v.children):
            return True
    return False


def _clause_before(ctx, sent, i):
    """Token từ sau dấu ; : . gần nhất trong câu tới trước vị trí i."""
    start = sent.start
    for t in ctx.doc[sent.start:i]:
        if t.text in (";", ":", ".", "!", "?") or t.text[-1] == "." and t.i + 1 < i and ctx.doc[t.i + 1].is_title:
            start = t.i + 1
    return [t for t in ctx.doc[start:i] if not t.is_space]


@matcher
def linker_splice(ctx):
    doc = ctx.doc
    for s in doc.sents:
        for x in s:
            comma, nxt = ctx.tok(x.i - 1), ctx.tok(x.i + 1)
            if x.lower_ not in LINKERS or comma is None or nxt is None or comma.i <= s.start or comma.text != ",":
                continue
            pre = _clause_before(ctx, s, comma.i)
            if not pre or pre[-1].tag_ in FINITE or pre[-1].pos_ in ("CCONJ", "ADP"):
                continue
            if [t.lower_ for t in pre[:2]] in (["the", "more"], ["the", "less"]) or not _independent_clause(pre):
                continue
            # "however it is wrapped" = dù được gói thế nào
            if x.lower_ == "however" and nxt.pos_ == "PRON" and ctx.low(x.i + 2) in BE and (
                    (vbn := ctx.tok(x.i + 3)) is not None and vbn.tag_ == "VBN") and (
                    (end := ctx.tok(x.i + 4)) is None or end.pos_ == "PUNCT"):
                continue
            j = nxt.i + 1 if nxt.text == "," else nxt.i
            if ctx.low(j) not in ("the", "it", "they", "there", "this", "these", "we", "he", "she", "i", "many", "some",
                                  "people", "a"):
                continue
            # vế sau cũng phải là mệnh đề: chủ ngữ thật nằm ngay sau từ nối
            if any(t.dep_ in SUBJ_X and j <= t.i < j + 6 for t in s):
                yield ctx.span(comma.i, j + 1, f"; {x.lower_}, {doc[j].text}")


@matcher
def comma_splice(ctx):
    doc = ctx.doc
    for s in doc.sents:
        for x in s:
            comma, v = ctx.tok(x.i - 1), ctx.tok(x.i + 1)
            if x.lower_ not in ("it", "they", "he", "she", "this", "there") or comma is None or v is None:
                continue
            if comma.i <= s.start or comma.text != "," or v.tag_ not in FINITE:
                continue
            pre = _clause_before(ctx, s, comma.i)
            if len(pre) < 4 or pre[0].pos_ not in ("NOUN", "PRON", "DET", "PROPN", "ADJ"):
                continue
            if pre[0].lower_ in ("overall", "all", "more", "what", "most", "last", "first"):
                continue
            if any(t.tag_ in ("WDT", "WP", "WRB") or t.text in ("“", "”", '"', ",") or t.lower_ in (
                    "that", "say", "argue", "believe", "think", "thinks", "and", "but", "so") for t in pre):
                continue
            if _independent_clause(pre):
                yield ctx.span(comma.i, x.i + 2, f". {x.text.capitalize()} {v.text}")


def _main_clause_after_adverbial(t):
    """"Although it is cheap many people avoid it": liên từ gắn vào mệnh đề phụ, còn động từ chính nằm ngoài."""
    v = t[0].head
    if t[0].dep_ in ("mark", "advmod", "prep") and v.dep_ in ("advcl", "ccomp") and v.head != v and v.head.i > t[0].i:
        root = v.head
        if root.tag_ in FINITE or any(c.tag_ in FINITE and c.dep_ in ("aux", "auxpass") for c in root.children):
            return True
    # "Although start with little the region improved": không có chủ ngữ ngay sau liên từ
    return t[1].tag_ in ("VB", "VBN", "VBG")


@matcher
def fragment(ctx):
    for s in ctx.doc.sents:
        t = [x for x in s if not x.is_space]
        if len(t) < 4 or len(t) > 25 or t[-1].text != "." or t[0].lower_ not in ("although", "whereas", "while", "because"):
            continue
        if t[1].lower_ == "of" or t[0].lower_ == "while" and t[1].tag_ == "IN" or _main_clause_after_adverbial(t):  # đủ mệnh đề chính, chỉ thiếu dấu phẩy
            continue
        finite = sum(x.tag_ in FINITE for x in t)
        if 1 <= finite <= 2 and sum(x.dep_ in SUBJ_X for x in t) == 1 and not any(x.text in (",", ";", ":") for x in t[2:]):
            yield ctx.span(t[0].i, t[-1].i + 1)


@matcher
def double_conj(ctx):
    doc = ctx.doc
    for s in doc.sents:
        t = [x for x in s if not x.is_space]
        if not t:
            continue
        first = t[0].lower_
        target = {"although": "but", "though": "but", "because": "so", "since": "so"}.get(first)
        for x in t[1:] if target else ():
            if x.lower_ != target or doc[x.i - 1].text != "," or sum(y.text == "," for y in t if y.i < x.i) != 1:
                continue
            nxt = ctx.tok(x.i + 1)
            # đảo ngữ "so must the response be" và "so that" là đúng
            if nxt is None or nxt.tag_ in ("MD", "VBZ", "VBP", "VBD", "IN", "RB", "JJ"):
                continue
            if any(y.dep_ in SUBJ_X and x.i < y.i < x.i + 5 for y in t):
                yield ctx.span(t[0].i, x.i + 1)
                break


@matcher
def despite_clause(ctx):
    for x in ctx.doc[:-2]:
        n, v = ctx.doc[x.i + 1], ctx.doc[x.i + 2]
        if x.lower_ == "despite" and n.lower_ in ("it", "they", "he", "she", "we", "there", "people") and v.tag_ in FINITE:
            yield ctx.span(x.i, x.i + 3, f"{match_case(x.text, 'although')} {n.text} {v.text}")


# ---------- diagnostic ----------
_BY_PCT = re.compile(r"\bby (?:about |around |approximately |roughly |nearly |almost )?(\d+(?:\.\d+)?) ?(%|percent\b|per cent\b)", re.I)
_FROM_TO = re.compile(r"from (?:\w+ ){0,2}(\d+(?:\.\d+)?) ?%?(?: in \d{4})? to (?:\w+ ){0,2}(\d+(?:\.\d+)?) ?%", re.I)


@diagnostic
def percent_point(ctx):
    for a, b in diagnostics.sentence_spans(ctx.text):
        sent = ctx.text[a:b]
        ft = _FROM_TO.search(sent)
        for m in _BY_PCT.finditer(sent) if ft else ():
            if abs(abs(float(ft[1]) - float(ft[2])) - float(m[1])) <= 0.55:
                yield a + m.start(), a + m.end(), sent[m.start():m.start(2)].rstrip() + " percentage points"


@diagnostic
def linker_repeat(ctx, min):
    openers = diagnostics.sentence_openers(ctx.text)
    for linker, n in Counter(o[0] for o in openers).items():
        if n >= min:
            _, a, b = [o for o in openers if o[0] == linker][-1]
            yield a, b, None


@diagnostic
def linker_density(ctx, min_ratio, min_sents):
    d = ctx.stats
    if d["sentence_count"] >= min_sents and d["opening_linker_ratio"] >= min_ratio:
        yield 0, 0, None


@diagnostic
def length(ctx):
    if ctx.stats["below_min_words"]:
        yield 0, 0, None


@diagnostic
def wall_of_text(ctx):
    if ctx.stats["wall_of_text"]:
        yield 0, 0, None
