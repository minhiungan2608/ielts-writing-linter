"""Xuất js/assets/linter-data.json.gz từ chính mã Python: rule, regex (dịch sang JS), tokenizer, từ điển, bảng động từ.

Không có dữ liệu nào phải chép tay sang TypeScript. Chạy lại sau mỗi lần đổi rules_bank.json hoặc linter/*.py.
"""
import gzip, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import spacy  # noqa: E402
from spacy.symbols import ORTH  # noqa: E402
from wordfreq import zipf_frequency  # noqa: E402
from linter import diagnostics as D, matchers as M, spelling as S  # noqa: E402

# Lớp ký tự của module re (str) viết bằng cú pháp JS cờ u
WORD, DIGIT = r"\p{L}\p{N}_", r"\p{Nd}"
SPACE = r"\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000"
CLASS = {"w": WORD, "d": DIGIT, "s": SPACE}
SYNTAX = set("^$\\.*+?()[]{}|/")

def to_js(p):
    """Dịch regex Python (unicode) sang nguồn regex JS tương đương khi dùng cờ u."""
    p = re.sub(r"^\(\?u\)", "", p)
    out, i = [], 0
    def escape(i, inside):
        c = p[i + 1]
        if c == "U": return f"\\u{{{int(p[i + 2:i + 10], 16):x}}}", i + 10
        if c == "u": return p[i:i + 6], i + 6
        if c in "nrtfv" or c.isdigit(): return p[i:i + 2], i + 2
        if c in CLASS: return CLASS[c] if inside else f"[{CLASS[c]}]", i + 2
        if not inside and c == "W": return f"[^{WORD}]", i + 2
        if not inside and c == "S": return f"[^{SPACE}]", i + 2
        if not inside and c == "b": return f"(?:(?<=[{WORD}])(?![{WORD}])|(?<![{WORD}])(?=[{WORD}]))", i + 2
        if c.isalpha(): raise ValueError(f"chưa hỗ trợ \\{c} trong {p[:60]}")
        return ("\\" + c if c in SYNTAX or inside and c == "-" else c), i + 2
    while i < len(p):
        c = p[i]
        if c == "\\":
            s, i = escape(i, False); out.append(s)
        elif c == "[":
            i += 1; neg = p[i] == "^"; i += neg
            body, minus_word, first = [], False, True
            while p[i] != "]" or first:
                first = False
                if p[i] == "\\" and p[i + 1] == "W":
                    if not neg: raise ValueError("\\W trong lớp không phủ định")
                    minus_word = True; i += 2
                elif p[i] == "\\":
                    s, i = escape(i, True); body.append(s)
                else:
                    body.append("\\" + p[i] if p[i] in "[" else p[i]); i += 1
            i += 1; b = "".join(body)
            out.append(f"(?:(?![{b}])[{WORD}])" if minus_word else f"[{'^' if neg else ''}{b}]")
        elif c == ".": out.append(r"[^\n]"); i += 1
        elif c == "$": out.append(r"(?=\n?(?![\s\S]))"); i += 1
        elif c in "{}" and not re.match(r"\{\d*,?\d*\}", p[i:]) and not re.search(r"\{\d*,?\d*$", p[:i]): out.append("\\" + c); i += 1
        else: out.append(c); i += 1
    return "".join(out)

def rx(p):
    return {"source": to_js(p.pattern), "flags": "iu" if p.flags & re.I else "u"}

def pairs(table):
    return [[to_js(p.pattern), re.sub(r"\\(\d)", r"$\1", r)] for p, r in table]

def pack_words():
    """Mỗi từ: ký tự độ dài phần đầu chung với từ trước, phần đuôi, và (nếu đủ phổ biến) một ký tự mã zipf x 100."""
    out, prev = [], ""
    for w in sorted(S.dictionary() - {""}):
        assert all("a" <= c <= "z" or "\u00c0" <= c < "\u0400" for c in w), w
        n = len(os.path.commonprefix([prev, w])); prev = w
        z = zipf_frequency(w, "en")
        out.append(chr(33 + min(n, 60)) + w[min(n, 60):] + (chr(0x400 + round(z * 100) - 270) if z >= S.MIN_CAND_ZIPF else ""))
    return "".join(out)

def build():
    bank = json.loads((ROOT / "linter/data/rules_bank.json").read_text(encoding="utf-8"))
    split = json.loads((ROOT / "reports/browser_split.json").read_text(encoding="utf-8"))
    assert split["rules_version"] == bank["version"], "chạy lại scripts/22_browser_split.py"
    rules = []
    for r in bank["rules"]:
        if split["rules"][r["rule_id"]]["group"] == "B":
            continue
        m = dict(r["matcher"])
        if m["type"] == "regex":
            assert not m.get("pos_not")
            fl = 0 if m.pop("case_sensitive") else re.I
            m = {"type": "regex", "pattern": rx(re.compile(m["pattern"], fl)), "exclude": rx(re.compile(m["exclude"], fl)) if m.get("exclude") else None}
        rules.append({"rule_id": r["rule_id"], "tier": r["tier"], "severity": r["severity"], "matcher": m, "suggest": r.get("suggest"), "explanation_vi": r["explanation_vi"]})
    t = spacy.blank("en").tokenizer
    assert t.token_match is None
    sp = next(r["matcher"] for r in bank["rules"] if r["rule_id"] == "lex.spelling")
    words = S.dictionary()
    proper = sorted({w for w in S.proper_nouns() if len(w) >= sp["min_len"]
                     and zipf_frequency(w, "en") >= sp["proper_zipf"]
                     and any(c in words and zipf_frequency(c, "en") >= sp["cand_zipf"]
                             and not (w.endswith("s") and w[:-1] == c) for c in S._edits1(w))})
    return {
        "rules_version": bank["version"], "rules": rules, "words": pack_words(), "proper": " ".join(proper),
        "spelling": {"terms": sorted(S.TERMS), "known": S.KNOWN, "irregular": S.IRREGULAR_PAST, "prefixed": to_js("^" + S.PREFIXED.pattern),
                     "prefix_stem_zipf": S.PREFIX_STEM_ZIPF, "blocked": to_js(S.BLOCKED.pattern),
                     "variants": [[to_js(p.pattern), re.sub(r"\\(\d)", r"$\1", r.format(c))] for p, r in S._VARIANTS for c in "sz"], "us_to_uk": pairs(S._US_TO_UK),
                     "our": to_js(S._OUR.pattern), "double_l": to_js(S._DOUBLE_L.pattern), "margin": S.MARGIN},
        "diagnostics": {"min_words": D.MIN_WORDS, "word": rx(D._WORD), "content": rx(D._CONTENT), "end": rx(D._END),
                        "abbr": rx(D._ABBR), "openers": rx(D.OPENERS), "by_pct": rx(M._BY_PCT), "from_to": rx(M._FROM_TO),
                        "stopwords": " ".join(sorted(D.STOPWORDS)), "repeated_min": D.REPEATED_MIN,
                        "repeated_limit": D.REPEATED_LIMIT, "long_sentence_words": D.LONG_SENTENCE_WORDS,
                        "wall_of_text_words": D.WALL_OF_TEXT_WORDS},
        "tokenizer": {**{k: rx(getattr(t, f).__self__) for k, f in (("prefix", "prefix_search"), ("suffix", "suffix_search"), ("infix", "infix_finditer"), ("url", "url_match"))},
                      "specials": {k: [x[ORTH] for x in v] for k, v in sorted(t.rules.items())}},
    }

if __name__ == "__main__":
    data = build()
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode()
    out = ROOT / "js/assets/linter-data.json.gz"
    raw = dump(data); out.write_bytes(gzip.compress(raw, 9, mtime=0))
    print(f"{len(data['rules'])} rule | thô {len(raw) / 1024:.0f} KB | gzip {out.stat().st_size / 1024:.1f} KB")
    print({k: round(len(gzip.compress(dump(v), 9)) / 1024, 1) for k, v in data.items()})
