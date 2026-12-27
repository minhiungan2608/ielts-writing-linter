"""Nạp rules_bank.json, chạy regex + matcher spaCy + diagnostic, trả về dict thuần JSON."""
import json
import re
import threading
from bisect import bisect_left
from pathlib import Path

import spacy

from . import diagnostics
from .matchers import DIAGNOSTICS, MATCHERS, Context
from .suggest import FUNCS, match_case

BANK_PATH = Path(__file__).parent / "data" / "rules_bank.json"
SEVERITY_ORDER = {"error": 0, "warn": 1, "info": 2}
TIERS = {"lexical", "syntax", "diagnostic"}
MODEL = "en_core_web_sm"
MAX_SUGGESTIONS = 5


def _as_list(suggestion):
    return [] if suggestion is None else [suggestion]


class _Rule:
    def __init__(self, spec):
        self.id, self.tier, self.severity = spec["rule_id"], spec["tier"], spec["severity"]
        self.explanation = spec["explanation_vi"]
        if self.severity not in SEVERITY_ORDER or self.tier not in TIERS:
            raise ValueError(f"{self.id}: tier/severity không hợp lệ")
        m = dict(spec["matcher"])
        self.type = m.pop("type")
        self.suggest = spec.get("suggest")
        if self.type == "regex":
            flags = 0 if m["case_sensitive"] else re.I
            self.pattern = re.compile(m["pattern"], flags)
            self.exclude = re.compile(m["exclude"], flags) if m.get("exclude") else None
            self.pos_not = m.get("pos_not")
            if self.suggest and "fn" in self.suggest and self.suggest["fn"] not in FUNCS:
                raise ValueError(f"{self.id}: không có hàm gợi ý {self.suggest['fn']}")
        else:
            registry = {"spacy": MATCHERS, "diagnostic": DIAGNOSTICS}[self.type]
            self.func = registry[m.pop("fn")]
            self.params = m

    def suggestion(self, matched):
        if not self.suggest:
            return None
        if "fn" in self.suggest:
            return FUNCS[self.suggest["fn"]](matched)
        out = self.suggest["map"].get(re.sub(r"\s+", " ", matched.lower().replace("’", "'")))
        return match_case(matched, out) if out else None

    def run(self, ctx):
        """Sinh (start_char, end_char, suggestion, candidates, explanation_vi)."""
        if self.type != "regex":
            for a, b, suggestion, *rest in self.func(ctx, **self.params):
                candidates = rest[0] if rest and rest[0] is not None else _as_list(suggestion)
                explanation = rest[1] if len(rest) > 1 and rest[1] else self.explanation
                yield a, b, suggestion, candidates, explanation
            return
        text = ctx.text
        for m in self.pattern.finditer(text):
            a, b = m.span()
            if self.exclude and self.exclude.search(text[max(0, a - 9):b + 12]):
                continue
            if self.pos_not:
                span = ctx.doc.char_span(a, b, alignment_mode="expand")
                if span is not None and any(t.pos_ == self.pos_not for t in span):
                    continue
            s = self.suggestion(m[0])
            yield a, b, s, _as_list(s), self.explanation


def resolve_overlaps(issues):
    """Không để hai cảnh báo đè lên nhau, để giao diện tô sáng và sửa một chạm an toàn.

    Khi va chạm, giữ theo thứ tự: mức nặng hơn; có gợi ý sửa; span ngắn hơn; đứng trước; rule_id.
    Cảnh báo bị ẩn sẽ hiện lại ở lần chạy sau nếu lỗi vẫn còn. Cảnh báo cấp bài (span rỗng) giữ một lần mỗi rule.
    """
    kept, starts, seen = [], [], set()
    for i in sorted(issues, key=lambda i: (SEVERITY_ORDER[i["severity"]], i["suggestion"] is None,
                                           i["end_char"] - i["start_char"], i["start_char"], i["rule_id"])):
        a, b = i["start_char"], i["end_char"]
        if a == b:
            if i["rule_id"] not in seen:
                seen.add(i["rule_id"])
                kept.append(i)
            continue
        k = bisect_left(starts, (a, b))
        if k and starts[k - 1][1] > a or k < len(starts) and starts[k][0] < b:
            continue
        starts.insert(k, (a, b))
        kept.append(i)
    return kept


class Linter:
    """Tái sử dụng một instance cho nhiều bài; nạp model một lần."""

    def __init__(self, bank_path=BANK_PATH, nlp=None):
        self.bank = json.loads(Path(bank_path).read_text(encoding="utf-8"))
        self.rules = [_Rule(r) for r in self.bank["rules"]]
        if len({r.id for r in self.rules}) != len(self.rules):
            raise ValueError("rule_id bị trùng trong rules bank")
        self.nlp = nlp or spacy.load(MODEL, disable=["ner"])

    def lint(self, text, task_type="TASK_2"):
        if not isinstance(text, str):
            raise TypeError("text phải là str")
        if task_type not in diagnostics.MIN_WORDS:
            raise ValueError(f"task_type phải thuộc {sorted(diagnostics.MIN_WORDS)}")
        stats = diagnostics.compute(text, task_type)
        ctx = Context(self.nlp(text), text, stats)
        found = []
        for rule in self.rules:
            for a, b, suggestion, candidates, explanation in rule.run(ctx):
                issue = {
                    "rule_id": rule.id, "tier": rule.tier, "severity": rule.severity,
                    "start_char": a, "end_char": b, "matched_text": text[a:b],
                    "suggestion": suggestion, "suggestions": candidates[:MAX_SUGGESTIONS],
                    "auto_fix": suggestion is not None and rule.severity == "error",
                    "explanation_vi": explanation,
                }
                found.append(issue)
        issues = sorted(resolve_overlaps(found), key=lambda i: (i["start_char"], i["end_char"], i["rule_id"]))
        return {"task_type": task_type, "rules_version": self.bank["version"], "issues": issues, "diagnostics": stats}


_default = None
_lock = threading.Lock()


def lint_essay(text, task_type="TASK_2"):
    """API tiện dụng: dùng chung một Linter mặc định, nạp ở lần gọi đầu."""
    global _default
    if _default is None:
        with _lock:
            if _default is None:
                _default = Linter()
    return _default.lint(text, task_type)
