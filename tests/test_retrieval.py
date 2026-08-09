from pathlib import Path

import pytest

from src.models.embeddings import GuidelineIndex
from src.tools.guideline_search import retrieve_guidelines


@pytest.fixture
def sample_kb(tmp_path: Path) -> Path:
    (tmp_path / "style.md").write_text(
        "# Style\n\nRemove unused imports and unused local variables before merging.\n",
        encoding="utf-8",
    )
    (tmp_path / "security.md").write_text(
        "# Security\n\nNever hardcode API keys or passwords in source code.\n",
        encoding="utf-8",
    )
    return tmp_path


class TestGuidelineIndex:
    def test_load_returns_chunk_count(self, sample_kb):
        index = GuidelineIndex()
        count = index.load(sample_kb)
        assert count == 2

    def test_query_returns_relevant_chunk(self, sample_kb):
        index = GuidelineIndex()
        index.load(sample_kb)
        results = index.query("this file has an unused import statement")
        assert results
        assert "unused imports" in results[0]

    def test_query_on_empty_index_returns_nothing(self, tmp_path):
        index = GuidelineIndex()
        index.load(tmp_path)
        assert index.query("anything") == []

    def test_unrelated_query_may_return_no_matches(self, sample_kb):
        index = GuidelineIndex()
        index.load(sample_kb)
        results = index.query("completely unrelated aerospace engineering topic")
        assert isinstance(results, list)


class TestRetrieveGuidelinesTool:
    def test_returns_message_when_no_matches(self, monkeypatch, tmp_path):
        empty_index = GuidelineIndex()
        empty_index.load(tmp_path)
        monkeypatch.setattr(
            "src.tools.guideline_search.get_guideline_index", lambda: empty_index
        )
        result = retrieve_guidelines("app.py", "some code")
        assert result == "No matching guidelines found."

    def test_returns_matches_joined(self, monkeypatch, sample_kb):
        index = GuidelineIndex()
        index.load(sample_kb)
        monkeypatch.setattr("src.tools.guideline_search.get_guideline_index", lambda: index)
        result = retrieve_guidelines("app.py", "import os  # unused import")
        assert "unused imports" in result
