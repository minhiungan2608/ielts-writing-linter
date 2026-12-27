"""Chỉ số định lượng, tính bằng quy tắc xác định (không dùng mô hình).

- Từ: chuỗi chữ/số; từ có gạch nối, dấu nháy (well-known, don't) và số có dấu ngăn (1,200.5) tính là một.
- Đoạn: dòng không trống.
- Câu: đoạn chữ kết thúc bằng . ! ? hoặc hết dòng; bỏ qua dấu chấm trong số và viết tắt thông dụng.
"""
import re
from collections import defaultdict

MIN_WORDS = {"TASK_1": 150, "TASK_2": 250}
REPEATED_MIN = 4
REPEATED_LIMIT = 10
LONG_SENTENCE_WORDS = 40
WALL_OF_TEXT_WORDS = 150

_WORD = re.compile(r"\d+(?:[.,]\d+)*(?:[-'’]?[^\W\d_]+)*(?:[-'’]\w+)*|[^\W_]+(?:[-'’][^\W_]+)*")
_CONTENT = re.compile(r"^[a-z]{4,}$")
_END = re.compile(r"[.!?]+[\"'”’)\]]*(?=\s|$)|(?<=[a-z]{2})[.!?]+(?=[A-Z][a-z])")
_ABBR = re.compile(r"(?:\b(?:e\.g|i\.e|vs|approx|Mr|Mrs|Ms|Dr|Prof|St|No|U\.S|U\.K|a\.m|p\.m)|\betc)\.$")
OPENERS = re.compile(
    r"^\W*(however|moreover|furthermore|in addition|additionally|therefore|thus|hence|consequently|as a result|"
    r"for example|for instance|firstly|secondly|thirdly|finally|lastly|besides|on the other hand|on the one hand|"
    r"in contrast|by contrast|in conclusion|overall|meanwhile|nevertheless|similarly|first of all|to begin with)\b", re.I)

# Chỉ loại từ chức năng tiếng Anh (từ 4 chữ trở lên) để giữ lại mọi từ nội dung như people, important, government...
STOPWORDS = frozenset("""
about above across after again against almost alone along already also although always among another anybody anyone
anything anywhere around because been before being below beneath beside besides between beyond both cannot could
does doing done during each either else elsewhere even ever everybody everyone everything everywhere except from
further have having hence here hers herself himself however inside instead into itself just many might mine more
moreover most much must myself near neither never nevertheless nobody none nonetheless nothing often once only onto
other others otherwise ours ourselves outside over quite rather really shall should since some somebody someone
something somewhere still such than that their theirs them themselves then there therefore these they this those
though through throughout thus toward towards under unless until upon very well were what whatever when where
whereas whether which whichever while whom whose will with within without would your yours yourself yourselves
""".split())


def words(text):
    return _WORD.findall(text)


def paragraphs(text):
    return [p for p in text.splitlines() if p.strip()]


def sentence_spans(text):
    """[(start, end)] theo dấu kết câu, không vượt qua xuống dòng."""
    spans = []
    for line in re.finditer(r"[^\r\n]+", text):
        start = line.start()
        for m in _END.finditer(text, line.start(), line.end()):
            rest = text[m.end():line.end()].lstrip()
            if (a := _ABBR.search(text[start:m.end()])) and rest and not (rest[0].isupper() and a[0].startswith(("etc", "a.m", "p.m"))):
                continue
            spans.append((start, m.end()))
            start = m.end()
        spans.append((start, line.end()))
    out = []
    for a, b in spans:
        seg = text[a:b]
        if words(seg):
            out.append((a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())))
    return out


def sentence_openers(text):
    """[(từ nối viết thường, start, end)] cho các câu mở đầu bằng từ nối."""
    out = []
    for a, b in sentence_spans(text):
        if m := OPENERS.match(text[a:b]):
            out.append((m[1].lower(), a + m.start(1), a + m.end(1)))
    return out


def repeated_words(text):
    """Top từ nội dung lặp từ 4 lần trở lên kèm vị trí [start_char, end_char]."""
    buckets = defaultdict(list)
    for m in _WORD.finditer(text):
        w = m[0].lower()
        if _CONTENT.match(w) and w not in STOPWORDS:
            buckets[w].append([m.start(), m.end()])
    ranked = sorted(((w, sp) for w, sp in buckets.items() if len(sp) >= REPEATED_MIN), key=lambda x: (-len(x[1]), x[0]))
    return [{"word": w, "count": len(sp), "spans": sp} for w, sp in ranked[:REPEATED_LIMIT]]


def long_sentences(text, spans=None):
    """Các câu vượt quá 40 từ kèm span để tô sáng."""
    out = []
    for a, b in (sentence_spans(text) if spans is None else spans):
        wc = len(words(text[a:b]))
        if wc > LONG_SENTENCE_WORDS:
            out.append({"start_char": a, "end_char": b, "word_count": wc})
    return out


def compute(text, task_type):
    n_words = len(words(text))
    sents = sentence_spans(text)
    n_sents = len(sents)
    n_open = len(sentence_openers(text))
    para_words = [len(words(p)) for p in paragraphs(text)]
    n_paras = len(para_words)
    min_words = MIN_WORDS[task_type]
    wall = (max(para_words, default=0) > WALL_OF_TEXT_WORDS) or (n_words >= min_words and n_paras == 1)
    return {
        "word_count": n_words,
        "min_words": min_words,
        "below_min_words": n_words < min_words,
        "paragraph_count": n_paras,
        "sentence_count": n_sents,
        "avg_sentence_length": round(n_words / n_sents, 1) if n_sents else 0.0,
        "opening_linker_count": n_open,
        "opening_linker_ratio": round(n_open / n_sents, 3) if n_sents else 0.0,
        "repeated_words": repeated_words(text),
        "long_sentences": long_sentences(text, sents),
        "wall_of_text": wall,
    }
