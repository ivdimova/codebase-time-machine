"""Maps commits to business features and architectural decisions."""

import re
from collections import defaultdict
from datetime import datetime
from typing import Any

from ..models import CommitInfo, FeatureEvolution


class FeatureMapper:
    """Maps commits to business features and tracks feature evolution."""

    def __init__(self) -> None:
        """Initialize the feature mapper."""
        self.feature_patterns = {
            "authentication": [
                r"\b(auth|login|logout|signin|signout|password|token|jwt|oauth|session)\b",
                r"\b(user|account|profile|registration|signup)\b"
            ],
            "payment": [
                r"\b(payment|billing|checkout|stripe|paypal|credit|card|invoice)\b",
                r"\b(subscription|pricing|plan|premium)\b"
            ],
            "api": [
                r"\b(api|endpoint|route|rest|graphql|webhook)\b",
                r"\b(request|response|http|json|xml)\b"
            ],
            "database": [
                r"\b(database|db|sql|migration|schema|table|model|orm)\b",
                r"\b(postgres|mysql|mongodb|redis|elasticsearch)\b"
            ],
            "ui_frontend": [
                r"\b(ui|frontend|component|react|vue|angular|css|html|style)\b",
                r"\b(button|form|modal|navbar|layout|theme)\b"
            ],
            "testing": [
                r"\b(test|spec|unittest|pytest|jest|cypress|mock|fixture)\b",
                r"\b(coverage|e2e|integration|unit)\b"
            ],
            "security": [
                r"\b(security|vulnerability|encryption|hash|salt|secure|csrf|xss)\b",
                r"\b(permission|authorization|role|access|admin)\b"
            ],
            "performance": [
                r"\b(performance|optimization|cache|speed|memory|cpu|load)\b",
                r"\b(benchmark|profile|latency|throughput)\b"
            ],
            "configuration": [
                r"\b(config|configuration|settings|environment|env|deploy)\b",
                r"\b(docker|kubernetes|ci|cd|build|pipeline)\b"
            ]
        }

        self.feature_commits: dict[str, list[CommitInfo]] = defaultdict(list)
        self.business_impact_keywords = {
            "high": ["breaking", "major", "release", "launch", "critical", "urgent"],
            "medium": ["feature", "enhancement", "improvement", "update"],
            "low": ["fix", "patch", "minor", "typo", "cleanup", "refactor"]
        }

    def analyze_commits(self, commits: list[CommitInfo]) -> dict[str, FeatureEvolution]:
        """Analyze commits and map them to features."""
        # Group commits by detected features
        for commit in commits:
            features = self._detect_features_in_commit(commit)
            for feature in features:
                self.feature_commits[feature].append(commit)

        # Create feature evolution objects
        feature_evolutions = {}
        for feature_name, feature_commits in self.feature_commits.items():
            evolution = self._create_feature_evolution(feature_name, feature_commits)
            feature_evolutions[feature_name] = evolution

        return feature_evolutions

    def _detect_features_in_commit(self, commit: CommitInfo) -> set[str]:
        """Detect which features a commit relates to."""
        detected_features = set()

        # Check commit message
        message_text = f"{commit.message} {' '.join(fc.path for fc in commit.files_changed)}"
        message_lower = message_text.lower()

        for feature_name, patterns in self.feature_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    detected_features.add(feature_name)
                    break

        return detected_features

    def _create_feature_evolution(
        self,
        feature_name: str,
        commits: list[CommitInfo]
    ) -> FeatureEvolution:
        """Create a feature evolution object from commits."""
        if not commits:
            raise ValueError(f"No commits provided for feature: {feature_name}")

        # Sort commits by timestamp
        sorted_commits = sorted(commits, key=lambda c: c.timestamp)

        # Extract key files (files most frequently changed for this feature)
        file_frequency = defaultdict(int)
        for commit in commits:
            for file_change in commit.files_changed:
                file_frequency[file_change.path] += 1

        key_files = [
            file_path for file_path, freq in
            sorted(file_frequency.items(), key=lambda x: x[1], reverse=True)[:10]
        ]

        # Identify major changes (commits with significant file changes)
        major_changes = []
        for commit in sorted_commits:
            total_changes = sum(fc.lines_added + fc.lines_deleted for fc in commit.files_changed)
            if total_changes > 100 or len(commit.files_changed) > 5:
                major_changes.append({
                    "commit_sha": commit.sha,
                    "timestamp": commit.timestamp.isoformat(),
                    "message": commit.message,
                    "impact": self._assess_change_impact(commit),
                    "files_affected": len(commit.files_changed),
                    "lines_changed": total_changes
                })

        # Determine current status
        current_status = self._determine_feature_status(feature_name, sorted_commits)

        return FeatureEvolution(
            feature_name=feature_name,
            related_commits=[c.sha for c in sorted_commits],
            key_files=key_files,
            introduction_date=sorted_commits[0].timestamp,
            major_changes=major_changes,
            current_status=current_status
        )

    def _assess_change_impact(self, commit: CommitInfo) -> str:
        """Assess the impact level of a commit."""
        message_lower = commit.message.lower()

        for impact_level, keywords in self.business_impact_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                return impact_level

        # Default based on file changes
        total_changes = sum(fc.lines_added + fc.lines_deleted for fc in commit.files_changed)
        if total_changes > 500:
            return "high"
        if total_changes > 100:
            return "medium"
        return "low"

    def _determine_feature_status(self, feature_name: str, commits: list[CommitInfo]) -> str:
        """Determine the current status of a feature."""
        if not commits:
            return "unknown"

        # Check recent commits (last 3 months) for activity
        recent_commits = [
            c for c in commits
            if (datetime.now() - c.timestamp).days <= 90
        ]

        latest_commit = max(commits, key=lambda c: c.timestamp)

        # Check for deprecation/removal indicators
        if any(
            word in latest_commit.message.lower()
            for word in ["remove", "delete", "deprecate", "disable"]
        ):
            return "deprecated"

        # Active if recent commits
        if recent_commits:
            return "active"

        # Inactive if no recent activity
        return "inactive"

    def get_feature_timeline(self, feature_name: str) -> dict[str, Any] | None:
        """Get a timeline of changes for a specific feature."""
        if feature_name not in self.feature_commits:
            return None

        commits = sorted(self.feature_commits[feature_name], key=lambda c: c.timestamp)

        timeline_events = []
        for commit in commits:
            timeline_events.append({
                "date": commit.timestamp.isoformat(),
                "event": commit.message,
                "author": commit.author_name,
                "impact": self._assess_change_impact(commit),
                "files_changed": len(commit.files_changed)
            })

        return {
            "feature_name": feature_name,
            "total_commits": len(commits),
            "first_commit": commits[0].timestamp.isoformat(),
            "last_commit": commits[-1].timestamp.isoformat(),
            "timeline": timeline_events
        }

    def get_cross_feature_dependencies(self) -> dict[str, list[str]]:
        """Identify commits that span multiple features."""
        cross_feature_commits = {}

        for commit in self._get_all_commits():
            detected_features = list(self._detect_features_in_commit(commit))
            if len(detected_features) > 1:
                cross_feature_commits[commit.sha] = {
                    "features": detected_features,
                    "message": commit.message,
                    "timestamp": commit.timestamp.isoformat()
                }

        return cross_feature_commits

    def _get_all_commits(self) -> list[CommitInfo]:
        """Get all commits from all features."""
        all_commits = []
        seen_shas = set()

        for commits in self.feature_commits.values():
            for commit in commits:
                if commit.sha not in seen_shas:
                    all_commits.append(commit)
                    seen_shas.add(commit.sha)

        return all_commits
