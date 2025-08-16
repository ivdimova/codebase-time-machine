"""Tests for query engine functionality."""

from datetime import datetime
from unittest.mock import Mock, patch

from ..core.query_engine import QueryEngine
from ..models import CommitInfo, FileChange, QueryResult


class TestQueryEngine:
    """Test cases for QueryEngine."""

    def test_initialization_without_api_key(self) -> None:
        """Test QueryEngine initialization without OpenAI API key."""
        engine = QueryEngine()
        assert engine.client is None
        assert engine.commits_data == []
        assert engine.semantic_data == {}

    @patch("codebase_time_machine.core.query_engine.OpenAI")
    def test_initialization_with_api_key(self, mock_openai: Mock) -> None:
        """Test QueryEngine initialization with OpenAI API key."""
        engine = QueryEngine("test-key")
        assert engine.client is not None
        mock_openai.assert_called_once_with(api_key="test-key")

    def test_load_data(self) -> None:
        """Test loading data into the query engine."""
        engine = QueryEngine()

        commit = CommitInfo(
            sha="abc123",
            message="Test commit",
            author_name="Test Author",
            author_email="test@example.com",
            committer_name="Test Author",
            committer_email="test@example.com",
            timestamp=datetime.now(),
            files_changed=[]
        )

        semantic_data = {"test": "data"}

        engine.load_data([commit], semantic_data)

        assert len(engine.commits_data) == 1
        assert engine.semantic_data == semantic_data

    def test_identify_query_intent_explanation(self) -> None:
        """Test query intent identification for explanation questions."""
        engine = QueryEngine()

        intent = engine._identify_query_intent("Why was this pattern introduced?")
        assert intent == "explanation"

        intent = engine._identify_query_intent("What was the reason for this change?")
        assert intent == "explanation"

    def test_identify_query_intent_temporal(self) -> None:
        """Test query intent identification for temporal questions."""
        engine = QueryEngine()

        intent = engine._identify_query_intent("When was authentication first added?")
        assert intent == "temporal"

        intent = engine._identify_query_intent("When was this feature introduced?")
        assert intent == "temporal"

    def test_identify_query_intent_ownership(self) -> None:
        """Test query intent identification for ownership questions."""
        engine = QueryEngine()

        intent = engine._identify_query_intent("Who wrote this module?")
        assert intent == "ownership"

        intent = engine._identify_query_intent("Which author contributed the most?")
        assert intent == "ownership"

    def test_extract_keywords(self) -> None:
        """Test keyword extraction from questions."""
        engine = QueryEngine()

        keywords = engine._extract_keywords("How did the authentication system evolve?")
        assert "authentication" in keywords
        assert "system" in keywords
        assert "evolve" in keywords
        assert "the" not in keywords  # Stop word should be removed

    def test_find_relevant_data(self) -> None:
        """Test finding relevant commits and files."""
        engine = QueryEngine()

        # Create test commit
        file_change = FileChange(path="auth/login.py", change_type="M")
        commit = CommitInfo(
            sha="abc123",
            message="Fix authentication bug",
            author_name="Test Author",
            author_email="test@example.com",
            committer_name="Test Author",
            committer_email="test@example.com",
            timestamp=datetime.now(),
            files_changed=[file_change]
        )

        engine.load_data([commit], {})

        relevant_commits, relevant_files = engine._find_relevant_data(
            "authentication issues", "explanation"
        )

        assert len(relevant_commits) == 1
        assert "auth/login.py" in relevant_files

    def test_generate_rule_based_answer_no_commits(self) -> None:
        """Test rule-based answer generation with no relevant commits."""
        engine = QueryEngine()

        answer = engine._generate_rule_based_answer(
            "test question", [], [], "general"
        )

        assert "No relevant commits found" in answer

    def test_generate_rule_based_answer_temporal(self) -> None:
        """Test rule-based answer for temporal questions."""
        engine = QueryEngine()

        commit = CommitInfo(
            sha="abc123",
            message="Add authentication",
            author_name="Test Author",
            author_email="test@example.com",
            committer_name="Test Author",
            committer_email="test@example.com",
            timestamp=datetime(2023, 1, 15),
            files_changed=[]
        )

        answer = engine._generate_rule_based_answer(
            "when was auth added", [commit], [], "temporal"
        )

        assert "abc123" in answer
        assert "2023-01-15" in answer
        assert "Test Author" in answer

    def test_query_without_openai(self) -> None:
        """Test querying without OpenAI API key."""
        engine = QueryEngine()

        commit = CommitInfo(
            sha="abc123",
            message="Add user authentication",
            author_name="Test Author",
            author_email="test@example.com",
            committer_name="Test Author",
            committer_email="test@example.com",
            timestamp=datetime.now(),
            files_changed=[]
        )

        engine.load_data([commit], {})

        result = engine.query("When was authentication added?")

        assert isinstance(result, QueryResult)
        assert result.query == "When was authentication added?"
        assert "abc123" in result.answer
        assert len(result.relevant_commits) > 0
        assert result.confidence > 0
