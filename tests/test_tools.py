from unittest.mock import patch

import pytest

from src.tools.diff_parser import parse_unified_diff
from src.tools.github_fetch import GitHubFetchError, PullRequestDiff, fetch_pull_request
from src.tools.linter import run_ruff

SAMPLE_DIFF = """\
diff --git a/app.py b/app.py
index 1111111..2222222 100644
--- a/app.py
+++ b/app.py
@@ -1,2 +1,4 @@
 def greet():
-    return "hi"
+    return "hello"
+
+def unused():
+    pass
"""


class TestDiffParser:
    def test_extracts_file_path(self):
        files = parse_unified_diff(SAMPLE_DIFF)
        assert len(files) == 1
        assert files[0].path == "app.py"

    def test_extracts_hunks_and_added_lines(self):
        files = parse_unified_diff(SAMPLE_DIFF)
        hunk = files[0].hunks[0]
        assert hunk.start_line == 1
        assert hunk.line_count == 4
        assert "    return \"hello\"" in hunk.added_lines
        assert "def unused():" in hunk.added_lines

    def test_empty_diff_returns_no_files(self):
        assert parse_unified_diff("") == []


class TestLinter:
    def test_detects_lint_issue(self):
        # F401: unused import
        content = "import os\n\n\ndef greet():\n    return 'hi'\n"
        issues = run_ruff("app.py", content)
        codes = [issue["code"] for issue in issues]
        assert "F401" in codes

    def test_clean_code_has_no_issues(self):
        content = "def greet() -> str:\n    return 'hi'\n"
        issues = run_ruff("app.py", content)
        assert issues == []

    def test_missing_ruff_executable_fails_safe(self):
        with patch("src.tools.linter.subprocess.run", side_effect=FileNotFoundError):
            assert run_ruff("app.py", "print(1)\n") == []

    def test_timeout_fails_safe(self):
        import subprocess

        with patch(
            "src.tools.linter.subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="ruff", timeout=30),
        ):
            assert run_ruff("app.py", "print(1)\n") == []

    def test_malformed_output_fails_safe(self):
        fake_result = type("FakeResult", (), {"stdout": "not json", "stderr": ""})()
        with patch("src.tools.linter.subprocess.run", return_value=fake_result):
            assert run_ruff("app.py", "print(1)\n") == []


class TestGitHubFetch:
    def test_rejects_non_pr_url(self):
        with pytest.raises(GitHubFetchError):
            fetch_pull_request("https://github.com/owner/repo")

    def test_fetches_diff_and_files(self):
        with patch("src.tools.github_fetch.requests.get") as mock_get:
            def side_effect(url, headers=None, timeout=None):
                if url.endswith("/pulls/1"):
                    return _fake_response(200, text="diff --git a/app.py b/app.py\n")
                if url.endswith("/files"):
                    return _fake_response(
                        200,
                        json_data=[
                            {
                                "filename": "app.py",
                                "status": "modified",
                                "raw_url": "https://raw.example/app.py",
                            }
                        ],
                    )
                if url == "https://raw.example/app.py":
                    return _fake_response(200, text="print('hi')\n")
                raise AssertionError(f"Unexpected URL: {url}")

            mock_get.side_effect = side_effect
            result = fetch_pull_request("https://github.com/owner/repo/pull/1")

            assert isinstance(result, PullRequestDiff)
            assert result.files == {"app.py": "print('hi')\n"}

    def test_raises_on_api_failure(self):
        with patch("src.tools.github_fetch.requests.get") as mock_get:
            mock_get.return_value = _fake_response(404, text="Not Found")
            with pytest.raises(GitHubFetchError):
                fetch_pull_request("https://github.com/owner/repo/pull/1")


def _fake_response(status_code: int, text: str = "", json_data=None):
    class FakeResponse:
        def __init__(self):
            self.status_code = status_code
            self.text = text

        def json(self):
            return json_data

    return FakeResponse()
