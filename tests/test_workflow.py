from typing import ClassVar
from unittest.mock import patch

import pytest

from src.agent.memory import WorkingMemory
from src.agent.workflow import ReviewInputError, run_review
from src.tools.github_fetch import PullRequestDiff

SAMPLE_DIFF = """\
diff --git a/app.py b/app.py
index 1111111..2222222 100644
--- a/app.py
+++ b/app.py
@@ -1,2 +1,3 @@
 def greet():
-    return "hi"
+    return "hello"
+    # trailing comment
"""


class FakeExecutor:
    captured_messages: ClassVar[list[str]] = []
    captured_handlers: ClassVar[list[dict]] = []

    def __init__(self, llm_client, tool_handlers):
        FakeExecutor.captured_handlers.append(tool_handlers)

    def run(self, initial_message):
        FakeExecutor.captured_messages.append(initial_message)
        return {"verdict": "comment", "summary": "ok", "findings": []}


@pytest.fixture(autouse=True)
def reset_fake_executor():
    FakeExecutor.captured_messages = []
    FakeExecutor.captured_handlers = []
    yield


def test_requires_exactly_one_input_source():
    with pytest.raises(ReviewInputError):
        run_review()

    with pytest.raises(ReviewInputError):
        run_review(diff_text="x", diff_file_path="y")


def test_missing_diff_file_raises(tmp_path):
    with pytest.raises(ReviewInputError):
        run_review(diff_file_path=str(tmp_path / "missing.diff"))


def test_diff_with_no_files_raises():
    with patch("src.agent.workflow.AgentExecutor", FakeExecutor), pytest.raises(ReviewInputError):
        run_review(diff_text="not a real diff")


def test_run_review_resolves_local_diff_and_builds_handlers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")

    with patch("src.agent.workflow.AgentExecutor", FakeExecutor):
        result = run_review(diff_text=SAMPLE_DIFF)

    assert result["verdict"] == "comment"
    assert "app.py" in FakeExecutor.captured_messages[0]

    handlers = FakeExecutor.captured_handlers[0]
    assert set(handlers) == {"retrieve_guidelines", "run_linter"}
    assert handlers["run_linter"]({"file_path": "app.py"}, WorkingMemory()) == "No lint issues found."


def test_linter_handler_skips_duplicate_calls_via_memory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")

    with patch("src.agent.workflow.AgentExecutor", FakeExecutor):
        run_review(diff_text=SAMPLE_DIFF)

    handlers = FakeExecutor.captured_handlers[0]
    memory = WorkingMemory()
    handlers["run_linter"]({"file_path": "app.py"}, memory)
    second_call_result = handlers["run_linter"]({"file_path": "app.py"}, memory)
    assert "already linted" in second_call_result


def test_guideline_handler_delegates_to_retrieve_guidelines(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")
    monkeypatch.setattr(
        "src.agent.workflow.retrieve_guidelines", lambda file_path, snippet: "stubbed guideline result"
    )

    with patch("src.agent.workflow.AgentExecutor", FakeExecutor):
        run_review(diff_text=SAMPLE_DIFF)

    handlers = FakeExecutor.captured_handlers[0]
    result = handlers["retrieve_guidelines"]({"file_path": "app.py", "snippet": "code"}, WorkingMemory())
    assert result == "stubbed guideline result"


def test_run_review_uses_github_fetch_for_pr_url(monkeypatch):
    monkeypatch.setattr(
        "src.agent.workflow.fetch_pull_request",
        lambda url: PullRequestDiff(
            diff_text="diff --git a/x.py b/x.py\n", files={"x.py": "print(1)\n"}
        ),
    )

    with patch("src.agent.workflow.AgentExecutor", FakeExecutor):
        result = run_review(pr_url="https://github.com/owner/repo/pull/1")

    assert result["verdict"] == "comment"
