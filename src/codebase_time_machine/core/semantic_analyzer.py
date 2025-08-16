"""Semantic analysis of code changes and evolution."""

import ast
import re
from pathlib import Path
from typing import Any

import textstat

from ..models import ArchitecturalPattern, CodeComplexity, CommitInfo


class SemanticAnalyzer:
    """Analyzes code semantically to understand patterns and evolution."""

    def __init__(self) -> None:
        """Initialize the semantic analyzer."""
        self.pattern_detectors = {
            "mvc": self._detect_mvc_pattern,
            "singleton": self._detect_singleton_pattern,
            "factory": self._detect_factory_pattern,
            "observer": self._detect_observer_pattern,
            "dependency_injection": self._detect_di_pattern,
        }

    def analyze_code_complexity(
        self,
        file_path: str,
        content: str,
        commit_sha: str,
        timestamp: Any
    ) -> CodeComplexity:
        """Analyze complexity metrics for a code file."""
        lines_of_code = len([line for line in content.splitlines() if line.strip()])

        # Basic complexity metrics
        cyclomatic_complexity = self._calculate_cyclomatic_complexity(content, file_path)
        halstead_difficulty = self._calculate_halstead_difficulty(content)
        maintainability_index = self._calculate_maintainability_index(content)

        return CodeComplexity(
            file_path=file_path,
            commit_sha=commit_sha,
            timestamp=timestamp,
            lines_of_code=lines_of_code,
            cyclomatic_complexity=cyclomatic_complexity,
            halstead_difficulty=halstead_difficulty,
            maintainability_index=maintainability_index
        )

    def detect_architectural_patterns(
        self,
        files_content: dict[str, str],
        commit_info: CommitInfo
    ) -> list[ArchitecturalPattern]:
        """Detect architectural patterns in the codebase."""
        patterns = []

        for pattern_name, detector in self.pattern_detectors.items():
            confidence = detector(files_content)
            if confidence > 0.5:
                patterns.append(ArchitecturalPattern(
                    pattern_name=pattern_name,
                    description=f"{pattern_name.upper()} pattern detected",
                    first_introduced_commit=commit_info.sha,
                    introduction_timestamp=commit_info.timestamp,
                    files_involved=list(files_content.keys()),
                    confidence_score=confidence
                ))

        return patterns

    def analyze_commit_semantic_meaning(self, commit: CommitInfo) -> dict[str, Any]:
        """Analyze the semantic meaning of a commit."""
        message = commit.message.lower()

        # Categorize commit type
        commit_type = self._categorize_commit_type(message)

        # Extract mentioned features/components
        features = self._extract_mentioned_features(message)

        # Determine business impact
        business_impact = self._assess_business_impact(commit)

        return {
            "commit_type": commit_type,
            "mentioned_features": features,
            "business_impact": business_impact,
            "risk_level": self._assess_risk_level(commit),
            "scope": self._determine_scope(commit)
        }

    def _calculate_cyclomatic_complexity(self, content: str, file_path: str) -> int:
        """Calculate cyclomatic complexity for code."""
        if not file_path.endswith((".py", ".js", ".ts", ".java", ".cpp", ".c")):
            return 1

        if file_path.endswith(".py"):
            return self._python_cyclomatic_complexity(content)

        # For other languages, use a simple heuristic
        complexity = 1  # Base complexity
        complexity_keywords = [
            "if", "elif", "else", "while", "for", "switch", "case",
            "catch", "except", "&&", "||", "?", ":"
        ]

        for keyword in complexity_keywords:
            complexity += content.lower().count(keyword)

        return complexity

    def _python_cyclomatic_complexity(self, content: str) -> int:
        """Calculate cyclomatic complexity for Python code."""
        try:
            tree = ast.parse(content)
            complexity = 1

            for node in ast.walk(tree):
                if isinstance(node, (ast.If, ast.While, ast.For, ast.AsyncFor)) or isinstance(node, ast.ExceptHandler):
                    complexity += 1
                elif isinstance(node, (ast.BoolOp,)):
                    complexity += len(node.values) - 1

            return complexity
        except SyntaxError:
            return 1

    def _calculate_halstead_difficulty(self, content: str) -> float:
        """Calculate Halstead difficulty metric."""
        # Simplified Halstead difficulty calculation
        operators = len(re.findall(r"[+\-*/=<>!&|^%]+", content))
        operands = len(re.findall(r"\b\w+\b", content))

        unique_operators = len(set(re.findall(r"[+\-*/=<>!&|^%]+", content)))
        unique_operands = len(set(re.findall(r"\b\w+\b", content)))

        if unique_operands == 0:
            return 0.0

        vocabulary = unique_operators + unique_operands
        length = operators + operands

        if vocabulary == 0:
            return 0.0

        difficulty = (unique_operators / 2) * (operands / unique_operands) if unique_operands > 0 else 0
        return min(difficulty, 100.0)  # Cap at 100

    def _calculate_maintainability_index(self, content: str) -> float:
        """Calculate maintainability index."""
        lines = len(content.splitlines())
        if lines == 0:
            return 100.0

        # Simplified maintainability index
        readability = textstat.flesch_reading_ease(content)
        complexity_penalty = min(self._calculate_cyclomatic_complexity(content, "temp.py") * 2, 50)
        length_penalty = min(lines / 10, 30)

        maintainability = max(0, 100 - complexity_penalty - length_penalty + (readability / 10))
        return min(maintainability, 100.0)

    def _detect_mvc_pattern(self, files_content: dict[str, str]) -> float:
        """Detect MVC architectural pattern."""
        mvc_indicators = 0
        total_files = len(files_content)

        if total_files == 0:
            return 0.0

        for file_path, content in files_content.items():
            lower_path = file_path.lower()
            lower_content = content.lower()

            # Check for MVC directory structure
            if any(mvc_dir in lower_path for mvc_dir in ["model", "view", "controller"]):
                mvc_indicators += 2

            # Check for MVC-related class names or patterns
            if any(pattern in lower_content for pattern in ["controller", "model", "view", "template"]):
                mvc_indicators += 1

        return min(mvc_indicators / total_files, 1.0)

    def _detect_singleton_pattern(self, files_content: dict[str, str]) -> float:
        """Detect Singleton pattern."""
        singleton_indicators = 0

        for content in files_content.values():
            if "class " in content and "__new__" in content:
                singleton_indicators += 1
            if "instance" in content.lower() and "none" in content.lower():
                singleton_indicators += 0.5

        return min(singleton_indicators / len(files_content), 1.0) if files_content else 0.0

    def _detect_factory_pattern(self, files_content: dict[str, str]) -> float:
        """Detect Factory pattern."""
        factory_indicators = 0

        for file_path, content in files_content.items():
            if "factory" in file_path.lower():
                factory_indicators += 2
            if "create" in content.lower() and "class" in content:
                factory_indicators += 1

        return min(factory_indicators / len(files_content), 1.0) if files_content else 0.0

    def _detect_observer_pattern(self, files_content: dict[str, str]) -> float:
        """Detect Observer pattern."""
        observer_indicators = 0

        for content in files_content.values():
            if any(term in content.lower() for term in ["observer", "subscribe", "notify", "event"]):
                observer_indicators += 1

        return min(observer_indicators / len(files_content), 1.0) if files_content else 0.0

    def _detect_di_pattern(self, files_content: dict[str, str]) -> float:
        """Detect Dependency Injection pattern."""
        di_indicators = 0

        for content in files_content.values():
            if any(term in content.lower() for term in ["inject", "container", "@autowired", "provider"]):
                di_indicators += 1

        return min(di_indicators / len(files_content), 1.0) if files_content else 0.0

    def _categorize_commit_type(self, message: str) -> str:
        """Categorize the type of commit based on message."""
        if any(word in message for word in ["fix", "bug", "patch", "hotfix"]):
            return "bugfix"
        if any(word in message for word in ["feat", "feature", "add", "implement"]):
            return "feature"
        if any(word in message for word in ["refactor", "cleanup", "reorganize"]):
            return "refactor"
        if any(word in message for word in ["doc", "comment", "readme"]):
            return "documentation"
        if any(word in message for word in ["test", "spec", "coverage"]):
            return "test"
        if any(word in message for word in ["perf", "performance", "optimize"]):
            return "performance"
        if any(word in message for word in ["style", "format", "lint"]):
            return "style"
        return "other"

    def _extract_mentioned_features(self, message: str) -> list[str]:
        """Extract feature/component names from commit message."""
        # Common feature-related patterns
        feature_patterns = [
            r"\b(auth|authentication|authorization)\b",
            r"\b(user|users|account)\b",
            r"\b(payment|billing|checkout)\b",
            r"\b(api|endpoint|route)\b",
            r"\b(database|db|migration)\b",
            r"\b(ui|interface|frontend)\b",
            r"\b(backend|server)\b",
            r"\b(test|testing|spec)\b",
            r"\b(config|configuration|settings)\b",
            r"\b(security|validation)\b"
        ]

        features = []
        for pattern in feature_patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            features.extend(matches)

        return list(set(features))

    def _assess_business_impact(self, commit: CommitInfo) -> str:
        """Assess the business impact of a commit."""
        files_changed = len(commit.files_changed)
        total_changes = sum(fc.lines_added + fc.lines_deleted for fc in commit.files_changed)

        if files_changed > 20 or total_changes > 1000:
            return "high"
        if files_changed > 5 or total_changes > 100:
            return "medium"
        return "low"

    def _assess_risk_level(self, commit: CommitInfo) -> str:
        """Assess the risk level of a commit."""
        message = commit.message.lower()

        # High risk indicators
        if any(term in message for term in ["migration", "schema", "breaking", "major"]):
            return "high"

        # Medium risk indicators
        if any(term in message for term in ["refactor", "security", "auth", "payment"]):
            return "medium"

        # Low risk (documentation, tests, minor fixes)
        if any(term in message for term in ["doc", "test", "typo", "format", "comment"]):
            return "low"

        return "medium"  # Default

    def _determine_scope(self, commit: CommitInfo) -> str:
        """Determine the scope of changes in a commit."""
        file_paths = [fc.path for fc in commit.files_changed]

        # Check if changes are in a single directory
        if len(set(Path(fp).parent for fp in file_paths)) == 1:
            return "single_module"

        # Check if changes span multiple modules
        if len(set(Path(fp).parts[0] for fp in file_paths if Path(fp).parts)) > 3:
            return "cross_cutting"

        return "multi_module"
