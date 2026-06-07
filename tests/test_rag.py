"""Unit tests for the RAG helper get_context()."""

from unittest.mock import MagicMock


def get_context(db, query):
    """Replicate app.py get_context() logic."""
    if db:
        try:
            results = db.similarity_search(query, k=2)
            return "\n".join([r.page_content for r in results])
        except Exception:
            return ""
    return ""


class TestGetContext:
    """Tests for get_context()."""

    def test_returns_empty_when_db_is_none(self):
        assert get_context(None, "anything") == ""

    def test_returns_empty_when_db_is_falsy(self):
        assert get_context(0, "query") == ""
        assert get_context(False, "query") == ""

    def test_returns_joined_page_content(self):
        doc1 = MagicMock()
        doc1.page_content = "First chunk"
        doc2 = MagicMock()
        doc2.page_content = "Second chunk"

        db = MagicMock()
        db.similarity_search.return_value = [doc1, doc2]

        result = get_context(db, "test query")
        assert result == "First chunk\nSecond chunk"
        db.similarity_search.assert_called_once_with("test query", k=2)

    def test_returns_single_result(self):
        doc = MagicMock()
        doc.page_content = "Only result"

        db = MagicMock()
        db.similarity_search.return_value = [doc]

        result = get_context(db, "query")
        assert result == "Only result"

    def test_returns_empty_on_no_results(self):
        db = MagicMock()
        db.similarity_search.return_value = []

        result = get_context(db, "query")
        assert result == ""

    def test_returns_empty_on_search_exception(self):
        db = MagicMock()
        db.similarity_search.side_effect = RuntimeError("index error")

        result = get_context(db, "query")
        assert result == ""

    def test_multiline_page_content(self):
        doc = MagicMock()
        doc.page_content = "Line 1\nLine 2\nLine 3"

        db = MagicMock()
        db.similarity_search.return_value = [doc]

        result = get_context(db, "query")
        assert "Line 1" in result
        assert "Line 3" in result
