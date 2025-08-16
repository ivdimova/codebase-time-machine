"""Git repository analysis and history extraction."""

import tempfile
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import git
from git import Repo

from ..models import CommitInfo, FileChange


class GitAnalyzer:
    """Analyzes git repositories and extracts historical information."""

    def __init__(self, repo_path: str) -> None:
        """Initialize with a repository path."""
        self.repo_path = Path(repo_path)
        self.repo: Repo | None = None

    def clone_repository(self, url: str, target_path: str | None = None) -> str:
        """Clone a repository from URL."""
        if target_path is None:
            target_path = tempfile.mkdtemp(prefix="ctm_")

        self.repo = Repo.clone_from(url, target_path)
        self.repo_path = Path(target_path)
        return str(self.repo_path)

    def open_repository(self, path: str) -> None:
        """Open an existing repository."""
        self.repo_path = Path(path)
        if not self.repo_path.exists():
            raise ValueError(f"Repository path does not exist: {path}")

        self.repo = Repo(str(self.repo_path))

    def get_all_commits(self, max_count: int | None = None) -> Iterator[CommitInfo]:
        """Get all commits from the repository."""
        if not self.repo:
            raise ValueError("No repository loaded")

        commits = self.repo.iter_commits(max_count=max_count)

        for commit in commits:
            file_changes = self._extract_file_changes(commit)

            yield CommitInfo(
                sha=commit.hexsha,
                message=commit.message.strip(),
                author_name=commit.author.name,
                author_email=commit.author.email,
                committer_name=commit.committer.name,
                committer_email=commit.committer.email,
                timestamp=datetime.fromtimestamp(commit.committed_date),
                files_changed=file_changes,
                stats=commit.stats.total
            )

    def get_commits_for_file(self, file_path: str) -> Iterator[CommitInfo]:
        """Get all commits that modified a specific file."""
        if not self.repo:
            raise ValueError("No repository loaded")

        commits = self.repo.iter_commits(paths=file_path)

        for commit in commits:
            file_changes = self._extract_file_changes(commit, filter_path=file_path)

            yield CommitInfo(
                sha=commit.hexsha,
                message=commit.message.strip(),
                author_name=commit.author.name,
                author_email=commit.author.email,
                committer_name=commit.committer.name,
                committer_email=commit.committer.email,
                timestamp=datetime.fromtimestamp(commit.committed_date),
                files_changed=file_changes,
                stats=commit.stats.total
            )

    def get_file_content_at_commit(self, file_path: str, commit_sha: str) -> str:
        """Get the content of a file at a specific commit."""
        if not self.repo:
            raise ValueError("No repository loaded")

        try:
            commit = self.repo.commit(commit_sha)
            blob = commit.tree[file_path]
            return blob.data_stream.read().decode("utf-8")
        except KeyError:
            raise FileNotFoundError(f"File {file_path} not found in commit {commit_sha}")

    def get_file_history(self, file_path: str) -> list[CommitInfo]:
        """Get the complete history of changes for a file."""
        return list(self.get_commits_for_file(file_path))

    def get_branch_commits(self, branch_name: str = "main") -> Iterator[CommitInfo]:
        """Get commits from a specific branch."""
        if not self.repo:
            raise ValueError("No repository loaded")

        try:
            commits = self.repo.iter_commits(branch_name)
        except git.exc.BadName:
            # Try master if main doesn't exist
            commits = self.repo.iter_commits("master")

        for commit in commits:
            file_changes = self._extract_file_changes(commit)

            yield CommitInfo(
                sha=commit.hexsha,
                message=commit.message.strip(),
                author_name=commit.author.name,
                author_email=commit.author.email,
                committer_name=commit.committer.name,
                committer_email=commit.committer.email,
                timestamp=datetime.fromtimestamp(commit.committed_date),
                files_changed=file_changes,
                stats=commit.stats.total
            )

    def _extract_file_changes(
        self,
        commit: git.Commit,
        filter_path: str | None = None
    ) -> list[FileChange]:
        """Extract file changes from a commit."""
        if not commit.parents:
            # Initial commit - all files are added
            changes = []
            for item in commit.tree.traverse():
                if item.type == "blob":  # It's a file
                    if filter_path is None or item.path == filter_path:
                        changes.append(FileChange(
                            path=item.path,
                            change_type="A",
                            lines_added=len(item.data_stream.read().decode("utf-8", errors="ignore").splitlines()),
                            lines_deleted=0
                        ))
            return changes

        changes = []
        parent = commit.parents[0]

        for diff in parent.diff(commit):
            if filter_path is not None and diff.a_path != filter_path and diff.b_path != filter_path:
                continue

            change_type = "M"  # Modified
            old_path = None

            if diff.new_file:
                change_type = "A"  # Added
            elif diff.deleted_file:
                change_type = "D"  # Deleted
            elif diff.renamed_file:
                change_type = "R"  # Renamed
                old_path = diff.a_path

            # Count line changes
            lines_added = 0
            lines_deleted = 0

            if hasattr(diff, "diff") and diff.diff:
                diff_text = diff.diff.decode("utf-8", errors="ignore")
                for line in diff_text.splitlines():
                    if line.startswith("+") and not line.startswith("+++"):
                        lines_added += 1
                    elif line.startswith("-") and not line.startswith("---"):
                        lines_deleted += 1

            changes.append(FileChange(
                path=diff.b_path or diff.a_path or "",
                change_type=change_type,
                lines_added=lines_added,
                lines_deleted=lines_deleted,
                old_path=old_path
            ))

        return changes

    def get_repository_stats(self) -> dict[str, Any]:
        """Get overall repository statistics."""
        if not self.repo:
            raise ValueError("No repository loaded")

        # Count total commits
        total_commits = sum(1 for _ in self.repo.iter_commits())

        # Get contributors
        contributors = set()
        for commit in self.repo.iter_commits():
            contributors.add(commit.author.email)

        # Get file extensions
        file_extensions = {}
        for item in self.repo.head.commit.tree.traverse():
            if item.type == "blob":
                ext = Path(item.path).suffix.lower()
                if ext:
                    file_extensions[ext] = file_extensions.get(ext, 0) + 1

        return {
            "total_commits": total_commits,
            "contributors": len(contributors),
            "file_extensions": file_extensions,
            "repository_age_days": (
                datetime.now() -
                datetime.fromtimestamp(
                    list(self.repo.iter_commits())[-1].committed_date
                )
            ).days
        }
