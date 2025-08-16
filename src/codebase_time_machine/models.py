"""Data models for the codebase time machine."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FileChange(BaseModel):
    """Represents a change to a file in a commit."""

    path: str
    change_type: str  # 'A' (added), 'M' (modified), 'D' (deleted), 'R' (renamed)
    lines_added: int = 0
    lines_deleted: int = 0
    old_path: str | None = None  # For renames


class CommitInfo(BaseModel):
    """Represents a git commit with metadata."""

    sha: str
    message: str
    author_name: str
    author_email: str
    committer_name: str
    committer_email: str
    timestamp: datetime
    files_changed: list[FileChange]
    stats: dict[str, int] = Field(default_factory=dict)  # total, insertions, deletions


class CodeComplexity(BaseModel):
    """Represents code complexity metrics for a file at a point in time."""

    file_path: str
    commit_sha: str
    timestamp: datetime
    lines_of_code: int
    cyclomatic_complexity: int
    halstead_difficulty: float
    maintainability_index: float


class OwnershipInfo(BaseModel):
    """Represents code ownership information."""

    file_path: str
    author_contributions: dict[str, int]  # author_email -> line_count
    primary_owner: str
    last_modified: datetime
    creation_date: datetime


class ArchitecturalPattern(BaseModel):
    """Represents an architectural pattern discovered in the codebase."""

    pattern_name: str
    description: str
    first_introduced_commit: str
    introduction_timestamp: datetime
    files_involved: list[str]
    confidence_score: float  # 0.0 to 1.0


class FeatureEvolution(BaseModel):
    """Tracks the evolution of a specific feature."""

    feature_name: str
    related_commits: list[str]
    key_files: list[str]
    introduction_date: datetime
    major_changes: list[dict[str, Any]]
    current_status: str  # active, deprecated, removed


class CodebaseSnapshot(BaseModel):
    """Represents the state of a codebase at a specific point in time."""

    commit_sha: str
    timestamp: datetime
    file_count: int
    total_lines: int
    language_distribution: dict[str, int]
    complexity_metrics: list[CodeComplexity]
    architectural_patterns: list[ArchitecturalPattern]


class QueryResult(BaseModel):
    """Result of a natural language query about the codebase."""

    query: str
    answer: str
    relevant_commits: list[str]
    relevant_files: list[str]
    confidence: float
    supporting_evidence: list[dict[str, Any]]
