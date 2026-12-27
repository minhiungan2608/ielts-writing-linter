import pytest

from linter import lint_essay


@pytest.fixture
def ids():
    """Tập rule_id nổ trên một đoạn ngắn, bỏ qua các rule cấp bài."""
    def run(text, task="TASK_2"):
        return {i["rule_id"] for i in lint_essay(text, task)["issues"]} - {"diag.length", "diag.linker-density"}
    return run
