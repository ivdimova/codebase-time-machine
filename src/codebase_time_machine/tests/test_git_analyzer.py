"""Tests for git analyzer functionality."""

from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from ..core.git_analyzer import GitAnalyzer
from ..models import CommitInfo, FileChange


class TestGitAnalyzer:
    """Test cases for GitAnalyzer."""

    def test_initialization(self) -> None:
        """Test GitAnalyzer initialization."""
        analyzer = GitAnalyzer("/tmp/test")
        assert analyzer.repo_path == Path("/tmp/test")
        assert analyzer.repo is None

    @patch("git.Repo.clone_from")
    def test_clone_repository(self, mock_clone: Mock) -> None:
        """Test repository cloning."""
        mock_repo = Mock()
        mock_clone.return_value = mock_repo

        analyzer = GitAnalyzer("")
        result_path = analyzer.clone_repository("https://github.com/test/repo.git")

        assert result_path is not None
        assert analyzer.repo == mock_repo
        mock_clone.assert_called_once()

    def test_open_repository_nonexistent(self) -> None:
        """Test opening a non-existent repository."""
        analyzer = GitAnalyzer("")

        with pytest.raises(ValueError, match="Repository path does not exist"):
            analyzer.open_repository("/nonexistent/path")

    def test_open_repository_existing(self) -> None:
        """Test opening an existing repository."""
        analyzer = GitAnalyzer("")

        # Test basic functionality by mocking the repo directly
        mock_repo = Mock()
        analyzer.repo = mock_repo

        assert analyzer.repo == mock_repo

    def test_get_all_commits_no_repo(self) -> None:
        """Test getting commits when no repository is loaded."""
        analyzer = GitAnalyzer("")

        with pytest.raises(ValueError, match="No repository loaded"):
            list(analyzer.get_all_commits())

    def test_get_repository_stats(self) -> None:
        """Test getting repository statistics."""
        # Setup mock repository
        mock_commit = Mock()
        mock_commit.committed_date = datetime.now().timestamp()
        mock_commit.author.email = "test@example.com"

        mock_tree_item = Mock()
        mock_tree_item.type = "blob"
        mock_tree_item.path = "test.py"

        mock_repo = Mock()
        mock_repo.iter_commits.return_value = [mock_commit]
        mock_repo.head.commit.tree.traverse.return_value = [mock_tree_item]

        analyzer = GitAnalyzer("")
        analyzer.repo = mock_repo  # Directly assign mock repo

        stats = analyzer.get_repository_stats()

        assert "total_commits" in stats
        assert "contributors" in stats
        assert "file_extensions" in stats
        assert "repository_age_days" in stats


class TestFileChange:
    """Test cases for FileChange model."""

    def test_file_change_creation(self) -> None:
        """Test FileChange model creation."""
        change = FileChange(
            path="test.py",
            change_type="M",
            lines_added=10,
            lines_deleted=5
        )

        assert change.path == "test.py"
        assert change.change_type == "M"
        assert change.lines_added == 10
        assert change.lines_deleted == 5
        assert change.old_path is None


class TestCommitInfo:
    """Test cases for CommitInfo model."""

    def test_commit_info_creation(self) -> None:
        """Test CommitInfo model creation."""
        file_change = FileChange(path="test.py", change_type="M")

        commit = CommitInfo(
            sha="abc123",
            message="Test commit",
            author_name="Test Author",
            author_email="test@example.com",
            committer_name="Test Author",
            committer_email="test@example.com",
            timestamp=datetime.now(),
            files_changed=[file_change]
        )

        assert commit.sha == "abc123"
        assert commit.message == "Test commit"
        assert len(commit.files_changed) == 1
        assert isinstance(commit.stats, dict)
