"""Kiểm chính tả thận trọng: tách rõ từ điển hợp lệ (SCOWL/Hunspell en_GB + en_US)
với nguồn tần suất xếp hạng ứng viên (wordfreq)."""
import gzip
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from wordfreq import zipf_frequency

LETTERS = "abcdefghijklmnopqrstuvwxyz"
PREFIXED = re.compile(r"(un|re|non|over|under|mis|pre|inter|micro|multi)")
PREFIX_STEM_ZIPF = 3.0
# Từ hợp lệ mà từ điển thiếu
TERMS = frozenset("""conching hulling winnowing outwits vlogger vloggers vlogging funder funders carless livable strived
benefitted benefitting coopetition influencer influencers petro""".split())
# Dạng sai có cách sửa đã biết mà phép sửa từng ký tự không tới được
KNOWN = {
    "cattles": "cattle", "morever": "moreover", "nowaday": "nowadays", "parallely": "in parallel", "develope": "develop",
    "sametime": "same time", "infact": "in fact", "lession": "lesson", "lessions": "lessons", "mildy": "mildly",
    "theire": "their", "goodnews": "good news", "platue": "plateau", "suicided": "died by suicide",
    "thier": "their", "wich": "which", "untill": "until", "beleive": "believe",
}
_DOUBLED = re.compile(r"(.)\1")
# (mẫu, thay thế): chỉ các khác biệt Anh–Mỹ có hệ thống
_VARIANTS = [(re.compile(p), r) for p, r in [
    (r"i[sz](e[sdr]?|ers|ing|ations?|ational|able)$", "i{}\\1"),
    (r"y[sz](e[sdr]?|ers|ing)$", "y{}\\1"),
]]
_US_TO_UK = [(re.compile(p), r) for p, r in [
    (r"ter(s?)$", r"tre\1"), (r"tered$", "tred"), (r"tering$", "tring"), (r"([bc])er(s?)$", r"\1re\2"),
    (r"ense(s|less)?$", r"ence\1"), (r"^(practi|licen)[cs]", r"\1s"), (r"mol([dt])", r"moul\1"), (r"smolder", "smoulder"),
    (r"^(arch|p|an|leuk|h|gyn|orthop|encyclop|f)e(?=[a-z]{3})", r"\1ae"), (r"^(arch)eo", r"\1aeo"), (r"^(medi)e?val", r"\1eval"),
    (r"^e(?=strogen|sophag|dema)", "oe"), (r"^(diarrh|f|hom)e", r"\1oe"), (r"sulf", "sulph"), (r"plow", "plough"),
    (r"maneuver", "manoeuvre"), (r"og(s)?$", r"ogue\1"), (r"ward$", "wards"), (r"meager", "meagre"),
]]
_OUR = re.compile(
    r"^(.*(?:col|fav|hon|lab|behavi|neighb|hum|rum|harb|vap|rig|val|vig|flav|sav|splend|tum|od|end|parl|arm|clam|glam))ou?r(.*)$")
_DOUBLE_L = re.compile(r"^(.+[aeiou])l{1,2}(ed|ing|ings|ers?|ors?)$")


@lru_cache(maxsize=1)
def dictionary():
    raw = (Path(__file__).parent / "data" / "en_words.txt.gz").read_bytes()
    return frozenset(gzip.decompress(raw).decode("utf-8").split("\n"))


@lru_cache(maxsize=1)
def proper_nouns():
    raw = (Path(__file__).parent / "data" / "en_proper.txt.gz").read_bytes()
    return frozenset(gzip.decompress(raw).decode("utf-8").split("\n"))


@lru_cache(maxsize=50_000)
def zipf(word):
    return zipf_frequency(word, "en")


def _strip_accents(w):
    return "".join(c for c in unicodedata.normalize("NFD", w) if unicodedata.category(c) != "Mn")


def _regional_variants(w):
    for rx, repl in _VARIANTS:
        for c in "sz":
            v = rx.sub(repl.format(c), w)
            if v != w:
                yield v
    for rx, repl in _US_TO_UK:
        v = rx.sub(repl, w)
        if v != w:
            yield v
    if m := _OUR.match(w):
        yield f"{m[1]}our{m[2]}"
        yield f"{m[1]}or{m[2]}"
    if m := _DOUBLE_L.match(w):
        yield f"{m[1]}l{m[2]}"
        yield f"{m[1]}ll{m[2]}"


@lru_cache(maxsize=50_000)
def is_valid(w):
    words = dictionary()
    if w in words or w in TERMS or any(v in words for v in _regional_variants(w)):
        return True
    if not w.isascii():
        plain = _strip_accents(w)
        if plain != w and plain in words:
            return True
    return False


def _edits1(w):
    s = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = {a + b[1:] for a, b in s if b}
    out |= {a + b[1] + b[0] + b[2:] for a, b in s if len(b) > 1}
    out |= {a + c + b[1:] for a, b in s if b for c in LETTERS}
    out |= {a + c + b for a, b in s for c in LETTERS}
    return out


def is_misspelled(w, cand_zipf=3.6, proper_zipf=2.8):
    """Chỉ nhận là sai khi từ không nằm trong từ điển SCOWL/Hunspell (Anh–Mỹ)
    và cách một từ thông dụng đúng một phép sửa (hoặc thuộc bảng KNOWN).
    wordfreq chỉ dùng để đo tần suất ứng viên và lọc danh từ riêng phổ biến trong SCOWL."""
    if is_valid(w) or w in REGULARISED:
        return False
    if w in KNOWN:
        return True
    if w in proper_nouns() and zipf(w) >= proper_zipf:
        return False
    words = dictionary()
    if m := PREFIXED.match(w):
        stem = w[m.end():]
        if len(stem) >= 4 and stem in words and zipf(stem) >= PREFIX_STEM_ZIPF:
            return False
    best = max((c for c in _edits1(w) if c in words), key=zipf, default=None)
    return best is not None and zipf(best) >= cand_zipf and not (w.endswith("s") and w[:-1] == best)


# ---------- xếp hạng ứng viên ----------
MIN_CAND_ZIPF = 2.7
MARGIN = 1.5            # ứng viên đầu phải hơn ứng viên nhì ít nhất chừng này mới tự đề xuất
VOWELS = frozenset("aeiouy")
# Không bao giờ đưa từ thô tục hoặc xúc phạm vào danh sách gợi ý
BLOCKED = re.compile(r"^(?:shit\w*|\w*fuck\w*|cunts?|bitch\w*|whor\w+|sluts?|milfs?|porn\w*|nigg(?:er|a)\w*|fagg\w+|cocks?|dicks?|dickhead|tits?|"
                     r"piss\w*|arses?|ass|asses|rap(?:e|ed|es|ing|ist|ists)|penis\w*|vagina\w*|anal|anus|cum|boobs?|sexy)$")
_SOUND = {frozenset(p) for p in ("cs", "ck", "sz", "gj", "vw", "fv", "td", "mn")}
_ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm")
_NEAR = {frozenset(r[i:i + 2]) for r in _ROWS for i in range(len(r) - 1)}
_ENDINGS = ("ing", "ed", "ly", "ies", "es", "s", "er", "est", "tion", "al", "ity")


@lru_cache(maxsize=1)
def _vocab():
    """{độ dài: [(từ, mặt nạ chữ cái)]} của các từ đủ thông dụng để làm ứng viên."""
    out = {}
    for w in dictionary():
        if len(w) > 2 and zipf_frequency(w, "en") >= MIN_CAND_ZIPF and not BLOCKED.search(w):
            out.setdefault(len(w), []).append((w, _mask(w)))
    return out


def _mask(w):
    m = 0
    for c in w:
        m |= 1 << (ord(c) & 31)
    return m


def _sub_cost(a, b):
    if a in VOWELS and b in VOWELS:
        return 0.6
    pair = frozenset((a, b))
    return 0.7 if pair in _SOUND or pair in _NEAR else 1.0


def edit_cost(w, c, limit=2.0):
    """Khoảng cách Damerau–Levenshtein có trọng số: lỗi hay gặp (chữ đôi, đảo chữ, nhầm nguyên âm) rẻ hơn."""
    inf = 99.0
    prev2, prev = None, [0.0]
    for j in range(1, len(c) + 1):
        prev.append(prev[-1] + _gap_cost(c, j - 1))
    for i in range(1, len(w) + 1):
        cur = [prev[0] + _gap_cost(w, i - 1)]
        for j in range(1, len(c) + 1):
            x, y = w[i - 1], c[j - 1]
            best = prev[j - 1] + (0 if x == y else _sub_cost(x, y))
            best = min(best, prev[j] + _gap_cost(w, i - 1), cur[j - 1] + _gap_cost(c, j - 1))
            if i > 1 and j > 1 and x != y and x == c[j - 2] and w[i - 2] == y:
                best = min(best, prev2[j - 2] + 0.6)
            cur.append(best)
        if min(cur) > limit:
            return inf
        prev2, prev = prev, cur
    return prev[-1]


def _gap_cost(s, i):
    """Giá của việc thừa/thiếu ký tự s[i]."""
    if i and s[i] == s[i - 1] or i + 1 < len(s) and s[i] == s[i + 1]:
        return 0.4
    return 0.7 if s[i] in VOWELS else 0.9


def _ending(w):
    return next((e for e in _ENDINGS if w.endswith(e)), "")


@lru_cache(maxsize=20_000)
def ranked_candidates(w, limit=5):
    """[(từ, điểm)] giảm dần. Điểm = độ phổ biến trừ giá sửa, cộng khi giữ nguyên chữ đầu và đuôi từ."""
    if w in KNOWN:
        return ((KNOWN[w], 99.0),)
    pool = {c for c in _edits1(w) if len(c) > 2 and zipf(c) >= MIN_CAND_ZIPF and c in dictionary() and not BLOCKED.search(c)}
    m = _mask(w)
    for n in range(len(w) - 2, len(w) + 3):
        pool.update(c for c, k in _vocab().get(n, ()) if c[0] == w[0] and (m ^ k).bit_count() <= 3)
    end, letters, scored = _ending(w), sorted(w), []
    for c in pool:
        cost = edit_cost(w, c)
        if c[0] == w[0] and len(c) == len(w) and sorted(c) == letters:  # đảo chữ không liền kề
            cost = min(cost, 1.0)
        if cost > 2:
            continue
        score = 0.7 * zipf(c) - 2.6 * cost
        if c[0] != w[0]:
            score -= 1.5
        if end and _ending(c) == end:
            score += 1.0
        scored.append((c, round(score, 3)))
    scored.sort(key=lambda x: (-x[1], x[0]))
    return tuple(scored[:limit])


def suggest(w, limit=5):
    """(gợi ý chắc chắn hoặc None, danh sách ứng viên xếp hạng)."""
    ranked = ranked_candidates(w, limit)
    names = [c for c, _ in ranked]
    clear = len(ranked) == 1 or len(ranked) > 1 and ranked[0][1] - ranked[1][1] >= MARGIN
    return (names[0] if names and clear else None), names


# ---------- động từ bất quy tắc bị thêm -ed (nguyên mẫu / V2 / V3) ----------
# Bỏ các dạng -ed vẫn được dùng: broadcasted, forecasted, strived, costed, leaded, putted, shined, hanged, weaved...
IRREGULAR_PAST = {k: tuple(v.split("/")) for k, v in (x.split("=") for x in """
arised=arise/arose/arisen awaked=awake/awoke/awoken beared=bear/bore/borne beated=beat/beat/beaten
becomed=become/became/become begined=begin/began/begun beginned=begin/began/begun binded=bind/bound/bound
bited=bite/bit/bitten bleeded=bleed/bled/bled blowed=blow/blew/blown breaked=break/broke/broken
breeded=breed/bred/bred bringed=bring/brought/brought builded=build/built/built bursted=burst/burst/burst
buyed=buy/bought/bought casted=cast/cast/cast catched=catch/caught/caught choosed=choose/chose/chosen
clinged=cling/clung/clung comed=come/came/come creeped=creep/crept/crept cutted=cut/cut/cut dealed=deal/dealt/dealt
digged=dig/dug/dug doed=do/did/done drawed=draw/drew/drawn drinked=drink/drank/drunk drived=drive/drove/driven
eated=eat/ate/eaten falled=fall/fell/fallen feeded=feed/fed/fed feeled=feel/felt/felt fighted=fight/fought/fought
finded=find/found/found flinged=fling/flung/flung forbidded=forbid/forbade/forbidden forbided=forbid/forbade/forbidden
foreseed=foresee/foresaw/foreseen forgeted=forget/forgot/forgotten forgetted=forget/forgot/forgotten
forgived=forgive/forgave/forgiven freezed=freeze/froze/frozen getted=get/got/got gived=give/gave/given
goed=go/went/gone grinded=grind/ground/ground growed=grow/grew/grown hitted=hit/hit/hit holded=hold/held/held
hurted=hurt/hurt/hurt keeped=keep/kept/kept knowed=know/knew/known layed=lay/laid/laid lended=lend/lent/lent
letted=let/let/let losed=lose/lost/lost maked=make/made/made meaned=mean/meant/meant meeted=meet/met/met
misunderstanded=misunderstand/misunderstood/misunderstood overcomed=overcome/overcame/overcome
oversleeped=oversleep/overslept/overslept overtaked=overtake/overtook/overtaken payed=pay/paid/paid
readed=read/read/read rebuilded=rebuild/rebuilt/rebuilt rided=ride/rode/ridden rised=rise/rose/risen
rosed=rise/rose/risen runned=run/ran/run sayed=say/said/said seeked=seek/sought/sought selled=sell/sold/sold
sended=send/sent/sent setted=set/set/set shaked=shake/shook/shaken shooted=shoot/shot/shot
shrinked=shrink/shrank/shrunk shutted=shut/shut/shut sinked=sink/sank/sunk sitted=sit/sat/sat
sleeped=sleep/slept/slept slided=slide/slid/slid speaked=speak/spoke/spoken spended=spend/spent/spent
spinned=spin/spun/spun splitted=split/split/split spreaded=spread/spread/spread springed=spring/sprang/sprung
standed=stand/stood/stood stealed=steal/stole/stolen sticked=stick/stuck/stuck stinged=sting/stung/stung
striked=strike/struck/struck sweared=swear/swore/sworn sweeped=sweep/swept/swept swimmed=swim/swam/swum
taked=take/took/taken teached=teach/taught/taught telled=tell/told/told thinked=think/thought/thought
throwed=throw/threw/thrown undergoed=undergo/underwent/undergone understanded=understand/understood/understood
undertaked=undertake/undertook/undertaken weared=wear/wore/worn weeped=weep/wept/wept winned=win/won/won
withdrawed=withdraw/withdrew/withdrawn withstanded=withstand/withstood/withstood writed=write/wrote/written
""".split())}
REGULARISED = frozenset(IRREGULAR_PAST)
