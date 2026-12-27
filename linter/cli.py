"""CLI: python -m linter essay.txt --task 2 [--format text|json] [--min-severity warn]"""
import argparse
import json
import sys
from pathlib import Path

from .engine import SEVERITY_ORDER, lint_essay


def build_parser():
    p = argparse.ArgumentParser(prog="ielts-lint", description="Linter thuần code cho IELTS Academic Writing")
    p.add_argument("file", nargs="?", default="-", help="file .txt UTF-8; bỏ trống hoặc '-' để đọc stdin")
    p.add_argument("--task", choices=["1", "2"], default="2")
    p.add_argument("--format", choices=["text", "json"], default="text", help="json: in nguyên dict kết quả, theo linter/schema.json")
    p.add_argument("--json", action="store_const", const="json", dest="format", help="viết tắt của --format json")
    p.add_argument("--min-severity", choices=list(SEVERITY_ORDER), default="info")
    return p


def main(argv=None):
    """Exit code: 0 = không có error, 1 = có error, 2 = lỗi đầu vào."""
    args = build_parser().parse_args(argv)
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"Không đọc được bài viết: {e}", file=sys.stderr)
        return 2
    result = lint_essay(text, f"TASK_{args.task}")
    has_error = any(i["severity"] == "error" for i in result["issues"])
    limit = SEVERITY_ORDER[args.min_severity]
    result["issues"] = [i for i in result["issues"] if SEVERITY_ORDER[i["severity"]] <= limit]
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(has_error)
    for i in result["issues"]:
        a = i["start_char"]
        line, col = text.count("\n", 0, a) + 1, a - (text.rfind("\n", 0, a) + 1) + 1
        fix = f" → {i['suggestion']!r}" if i["suggestion"] is not None else (
            f" → {' / '.join(i['suggestions'])}?" if i["suggestions"] else "")
        what = f"{i['matched_text']!r}{fix}  " if i["matched_text"] else ""
        print(f"{line}:{col}  {i['severity']:5}  {what}{i['explanation_vi']}  [{i['rule_id']}]")
    d = result["diagnostics"]
    print(f"\n{len(result['issues'])} cảnh báo | {d['word_count']} từ, {d['paragraph_count']} đoạn, "
          f"{d['sentence_count']} câu, TB {d['avg_sentence_length']} từ/câu, "
          f"{d['opening_linker_ratio']:.0%} câu mở bằng từ nối")
    return int(has_error)
