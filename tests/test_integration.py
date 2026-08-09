import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.agent.workflow import run_review
from src.models.embeddings import get_guideline_index

DIFF = """\
diff --git a/app.py b/app.py
index 1111111..2222222 100644
--- a/app.py
+++ b/app.py
@@ -1,2 +1,4 @@
 def greet():
-    return "hi"
+    return "hello"
+
+import os
"""


def _tool_use(name: str, tool_input: dict, block_id: str = "call"):
    return SimpleNamespace(type="tool_use", name=name, input=tool_input, id=block_id)


class ScriptedLLMClient:
    """Stands in for the real Anthropic client with a scripted response sequence."""

    def __init__(self, responses: list[list]) -> None:
        self._responses = responses
        self.calls = 0

    def create_message(self, **kwargs):
        response = self._responses[self.calls]
        self.calls += 1
        return SimpleNamespace(content=response)


@pytest.fixture(autouse=True)
def clear_guideline_cache():
    get_guideline_index.cache_clear()
    yield
    get_guideline_index.cache_clear()


def test_full_review_pipeline_end_to_end(tmp_path, monkeypatch):
    """Exercises real diff parsing, real linting, and real guideline retrieval together,
    with only the LLM call itself scripted."""
    monkeypatch.chdir(tmp_path)

    repo_root = Path(__file__).resolve().parent.parent
    shutil.copytree(repo_root / "data" / "knowledge_base", tmp_path / "data" / "knowledge_base")
    (tmp_path / "app.py").write_text(
        "def greet():\n    return 'hello'\n\nimport os\n", encoding="utf-8"
    )

    responses = [
        [_tool_use("run_linter", {"file_path": "app.py"}, "c1")],
        [_tool_use("retrieve_guidelines", {"file_path": "app.py", "snippet": "import os"}, "c2")],
        [
            _tool_use(
                "submit_review",
                {
                    "verdict": "request_changes",
                    "summary": "Found an unused import.",
                    "findings": [
                        {
                            "file": "app.py",
                            "line_start": 4,
                            "line_end": 4,
                            "severity": "warning",
                            "category": "style",
                            "message": "Unused import os.",
                            "suggested_fix": "Remove the import.",
                        }
                    ],
                },
                "c3",
            )
        ],
    ]
    fake_client = ScriptedLLMClient(responses)
    monkeypatch.setattr("src.agent.workflow.LLMClient", lambda: fake_client)

    result = run_review(diff_text=DIFF)

    assert result["verdict"] == "request_changes"
    assert result["findings"][0]["file"] == "app.py"
    assert fake_client.calls == 3
