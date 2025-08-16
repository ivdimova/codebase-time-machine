"""Code ownership and contribution tracking."""

from collections import defaultdict
from datetime import datetime

from ..models import CommitInfo, OwnershipInfo


class OwnershipTracker:
    """Tracks code ownership and contributor statistics."""

    def __init__(self) -> None:
        """Initialize the ownership tracker."""
        self.file_ownership: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.file_creation_dates: dict[str, datetime] = {}
        self.file_last_modified: dict[str, datetime] = {}

    def process_commit(self, commit: CommitInfo) -> None:
        """Process a commit to update ownership information."""
        for file_change in commit.files_changed:
            file_path = file_change.path

            # Track file creation
            if file_change.change_type == "A":
                self.file_creation_dates[file_path] = commit.timestamp

            # Update last modified time
            self.file_last_modified[file_path] = commit.timestamp

            # Track contributions (lines added count toward ownership)
            if file_change.lines_added > 0:
                self.file_ownership[file_path][commit.author_email] += file_change.lines_added

    def get_file_ownership(self, file_path: str) -> OwnershipInfo:
        """Get ownership information for a specific file."""
        contributions = dict(self.file_ownership[file_path])

        if not contributions:
            raise ValueError(f"No ownership data found for file: {file_path}")

        # Determine primary owner (highest contributor)
        primary_owner = max(contributions.items(), key=lambda x: x[1])[0]

        return OwnershipInfo(
            file_path=file_path,
            author_contributions=contributions,
            primary_owner=primary_owner,
            last_modified=self.file_last_modified.get(file_path, datetime.now()),
            creation_date=self.file_creation_dates.get(file_path, datetime.now())
        )

    def get_top_contributors(self, limit: int = 10) -> list[dict[str, any]]:
        """Get top contributors across the entire codebase."""
        author_totals: dict[str, int] = defaultdict(int)

        for file_contributions in self.file_ownership.values():
            for author, lines in file_contributions.items():
                author_totals[author] += lines

        sorted_contributors = sorted(
            author_totals.items(),
            key=lambda x: x[1],
            reverse=True
        )[:limit]

        return [
            {"author": author, "total_lines": lines, "files_owned": self._count_files_owned(author)}
            for author, lines in sorted_contributors
        ]

    def get_ownership_distribution(self) -> dict[str, dict[str, float]]:
        """Get ownership distribution statistics."""
        distribution = {}

        for file_path, contributions in self.file_ownership.items():
            total_lines = sum(contributions.values())
            if total_lines > 0:
                distribution[file_path] = {
                    author: (lines / total_lines) * 100
                    for author, lines in contributions.items()
                }

        return distribution

    def _count_files_owned(self, author: str) -> int:
        """Count files where the author is the primary owner."""
        owned_files = 0

        for file_contributions in self.file_ownership.values():
            if file_contributions:
                primary_owner = max(file_contributions.items(), key=lambda x: x[1])[0]
                if primary_owner == author:
                    owned_files += 1

        return owned_files

    def get_file_stability_metrics(self) -> dict[str, dict[str, any]]:
        """Get stability metrics for files (how often they change)."""
        file_metrics = {}

        for file_path in self.file_ownership.keys():
            total_contributors = len(self.file_ownership[file_path])
            total_contributions = sum(self.file_ownership[file_path].values())

            # Simple stability score: fewer contributors = more stable
            stability_score = max(0, 100 - (total_contributors * 10))

            file_metrics[file_path] = {
                "total_contributors": total_contributors,
                "total_contributions": total_contributions,
                "stability_score": stability_score,
                "creation_date": self.file_creation_dates.get(file_path),
                "last_modified": self.file_last_modified.get(file_path)
            }

        return file_metrics
