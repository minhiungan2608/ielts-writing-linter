"""Hàm sinh gợi ý cho rule regex. Gợi ý luôn là chuỗi thay thế trực tiếp cho matched_text, hoặc None."""
import re

FUNCS = {}


def fn(f):
    FUNCS[f.__name__] = f
    return f


def match_case(src, out):
    return out[:1].upper() + out[1:] if src[:1].isupper() else out


@fn
def swap_article(s):
    a, rest = s.split(" ", 1)
    return match_case(a, "an" if a.lower() == "a" else "a") + " " + rest


@fn
def keep_first_word(s):
    return s.split()[0]


@fn
def drop_article_before_determiner(s):
    first, second = s.split()
    if second.lower() in ("a", "an", "the"):
        return None  # không biết giữ mạo từ nào
    return match_case(first, second)


@fn
def singular(s):
    if s.lower().endswith("ies"):
        return s[:-3] + "y"
    return s[:-1]


@fn
def between_and(s):
    if s.lower().startswith("between"):
        return re.sub(r" (?:to|until|till) ", " and ", s, count=1)
    return s.replace(" and ", " to ", 1)


@fn
def insert_for(s):
    head, rest = s.split(" ", 1)
    return f"{head} for {rest}"


@fn
def drop_more_most(s):
    out = re.sub(r"\b(?:more|most) ", "", s, count=1, flags=re.I)
    return match_case(s, out)


@fn
def than(s):
    return s[:-4] + "than"


@fn
def its(s):
    return re.sub(r"(?i)^(it)['’]s", r"\1s", s)


@fn
def number_of(s):
    return re.sub(r"(?i)amount", lambda m: match_case(m[0], "number"), s, count=1)


@fn
def expand_contraction(s):
    core = s.rstrip()
    if core != s:
        return expand_contraction(core) + s[len(core):]
    low = s.lower().replace("’", "'")
    special = {"can't": "cannot", "won't": "will not", "i'm": "I am"}
    if low in special:
        out = special[low]
    elif low.endswith("n't"):
        out = low[:-3] + " not"
    else:
        head, tail = low.split("'")
        out = head + {"re": " are", "ve": " have", "ll": " will", "s": " is", "m": " am"}[tail]
        out = "I" + out[1:] if head == "i" else out
    return match_case(s, out)


@fn
def drop_given(s):
    return re.sub(r"(?i)\b(?:given|provided) ", "", s, count=1)


@fn
def drop_opinion(s):
    return "I" + re.search(r"(?i)\bi( .+)$", s)[1]


@fn
def strip_leading_space(s):
    return s.strip()


@fn
def add_space(s):
    return s + " "


@fn
def upper(s):
    return s.upper()


@fn
def capitalize(s):
    return s[:1].upper() + s[1:]


@fn
def decimal_point(s):
    return s.replace(",", ".")


@fn
def hyphenate_age(s):
    return re.search(r"\d+", s)[0] + "-year-old "


@fn
def comma_after_linker(s):
    head, tail = s.rsplit(" ", 1)
    return f"{head}, {tail}"


@fn
def drop_trailing_conj(s):
    return re.sub(r"\s+(?:but|so)$", "", s, flags=re.I)


@fn
def drop_redundant_word(s):
    if re.search(r" (?:again|back|together)$", s, re.I):
        return re.sub(r" (?:again|back|together)$", "", s, flags=re.I)
    return match_case(s, re.sub(r"^(?:unexpected|free|mutual) ", "", s, flags=re.I))


@fn
def double_comp_and(s):
    w = s.split()[-1]
    return match_case(s, f"{w} and {w.lower()}")


@fn
def opinion_prep_fix(s):
    low = s.lower()
    poss = "our" if " our " in f" {low} " else "my"
    if "point of view" in low:
        out = f"from {poss} point of view"
    elif "perspective" in low:
        out = f"from {poss} perspective"
    elif "view" in low:
        out = f"in {poss} view"
    else:
        out = f"in {poss} opinion"
    return match_case(s, out)


@fn
def insert_to(s):
    head, tail = s.split(" ", 1)
    return f"{head} to {tail}"


@fn
def drop_up(s):
    return re.sub(r"(?i) up ", " ", s, count=1)


@fn
def for_to_in(s):
    return re.sub(r"(?i) for$", " in", s)


@fn
def do_to_make(s):
    head, tail = s.split(" ", 1)
    repl = {"do": "make", "does": "makes", "did": "made", "doing": "making", "done": "made"}[head.lower()]
    return f"{match_case(head, repl)} {tail}"


@fn
def marry_fix(s):
    if s.lower().startswith(("marry ", "marries ", "marrying ")):
        return s.split(" ", 1)[0]
    return re.sub(r"(?i)\bwith\b", "to", s, count=1)


@fn
def drop_be_agree(s):
    parts = s.split()
    be, rest = parts[0].lower(), parts[1:]
    if any(w.lower() == "not" for w in rest):
        return None
    verb = rest[-1]
    if be == "is":
        rest[-1] = verb + "s"
    elif be in ("was", "were"):
        rest[-1] = verb + "d"
    return match_case(s, " ".join(rest))


@fn
def fix_modal_able(s):
    first = s.split(" ", 1)[0].lower().replace("’", "'")
    if first in ("can", "could", "cannot", "can't"):
        return re.sub(r"(?i) able to$", "", s)
    return re.sub(r"(?i) able to$", " be able to", s)


@fn
def drop_of(s):
    if s.lower().endswith(" time"):
        return re.sub(r"(?i) of ", " of the ", s, count=1)
    return re.sub(r"(?i) of ", " ", s, count=1)


@fn
def almost_to_most(s):
    head, tail = s.split(" ", 1)
    return f"{head} all {tail}"


@fn
def much_to_many(s):
    return re.sub(r"(?i)\bmuch\b", "many", s, count=1)


@fn
def end_to(s):
    return re.sub(r"(?i) (?:on|for|about)$", " to", s)


@fn
def end_on(s):
    return re.sub(r"(?i) to$", " on", s)


@fn
def fix_adj_prep(s):
    head = s.split(" ", 1)[0]
    prep = {"addicted": "to", "famous": "for", "aware": "of", "proud": "of", "interested": "in"}[head.lower()]
    return f"{head} {prep}"


@fn
def because_to_that(s):
    return re.sub(r"(?i) because$", " that", s)


@fn
def indefinite_sva_fix(s):
    head, v = s.split(" ", 1)
    fix = {"are": "is", "were": "was", "have": "has"}[v.lower()]
    return f"{head} {fix}"


@fn
def insert_the_most(s):
    return re.sub(r"(?i) of most$", " of the most", s)
