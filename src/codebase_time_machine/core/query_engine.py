"""Natural language query engine for codebase exploration."""

import re
from collections import defaultdict
from typing import Any

from openai import OpenAI

from ..models import CommitInfo, QueryResult


class QueryEngine:
    """Handles natural language queries about codebase evolution."""

    def __init__(self, openai_api_key: str | None = None) -> None:
        """Initialize the query engine."""
        self.client = OpenAI(api_key=openai_api_key) if openai_api_key else None
        self.commits_data: list[CommitInfo] = []
        self.semantic_data: dict[str, Any] = {}

    def load_data(self, commits: list[CommitInfo], semantic_data: dict[str, Any]) -> None:
        """Load commit and semantic data for querying."""
        self.commits_data = commits
        self.semantic_data = semantic_data

    def query(self, question: str) -> QueryResult:
        """Answer a natural language question about the codebase."""
        # Preprocess the question to identify intent
        intent = self._identify_query_intent(question)

        # Find relevant commits and files
        relevant_commits, relevant_files = self._find_relevant_data(question, intent)

        # Generate answer
        if self.client:
            answer = self._generate_ai_answer(question, relevant_commits, relevant_files)
            confidence = 0.8
        else:
            answer = self._generate_rule_based_answer(question, relevant_commits, relevant_files, intent)
            confidence = 0.6

        # Collect supporting evidence
        evidence = self._collect_evidence(relevant_commits, relevant_files)

        return QueryResult(
            query=question,
            answer=answer,
            relevant_commits=[c.sha for c in relevant_commits[:10]],
            relevant_files=relevant_files[:20],
            confidence=confidence,
            supporting_evidence=evidence
        )

    def _identify_query_intent(self, question: str) -> str:
        """Identify the intent of the user's question."""
        lower_q = question.lower()

        if any(word in lower_q for word in ["why", "reason", "purpose", "motivation"]):
            return "explanation"
        if any(word in lower_q for word in ["when", "introduced", "added", "first"]):
            return "temporal"
        if any(word in lower_q for word in ["who", "author", "contributor", "owner"]):
            return "ownership"
        if any(word in lower_q for word in ["how", "evolved", "changed", "development"]):
            return "evolution"
        if any(word in lower_q for word in ["show", "display", "list", "find"]):
            return "discovery"
        return "general"

    def _find_relevant_data(self, question: str, intent: str) -> tuple[list[CommitInfo], list[str]]:
        """Find commits and files relevant to the question."""
        relevant_commits = []
        relevant_files = set()

        # Extract keywords from question
        keywords = self._extract_keywords(question)

        for commit in self.commits_data:
            relevance_score = 0

            # Check for exact SHA matches first (highest priority)
            for keyword in keywords:
                if len(keyword) >= 6 and re.match(r"^[a-f0-9]+$", keyword):
                    if commit.sha.lower().startswith(keyword.lower()):
                        relevance_score += 20  # Very high score for SHA matches
                        break

            # Check commit message relevance
            for keyword in keywords:
                if keyword.lower() in commit.message.lower():
                    relevance_score += 2

            # Check file path relevance
            for file_change in commit.files_changed:
                for keyword in keywords:
                    if keyword.lower() in file_change.path.lower():
                        relevance_score += 1

                # Add all files from relevant commits
                if relevance_score > 0:
                    relevant_files.add(file_change.path)

            # Intent-specific filtering
            if intent == "temporal" and any(word in commit.message.lower() for word in ["add", "implement", "introduce"]):
                relevance_score += 3
            elif intent == "explanation" and any(word in commit.message.lower() for word in ["refactor", "fix", "improve"]):
                relevance_score += 2

            if relevance_score > 0:
                relevant_commits.append(commit)

        # Sort by relevance (you could implement a more sophisticated scoring)
        relevant_commits.sort(key=lambda c: len([kw for kw in keywords if kw.lower() in c.message.lower()]), reverse=True)

        return relevant_commits[:50], list(relevant_files)

    def _extract_keywords(self, question: str) -> list[str]:
        """Extract keywords from the question."""
        # Remove common words and extract meaningful terms
        stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "how", "what", "when", "where", "why", "who", "which", "is", "was", "are", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "should", "could", "can", "may", "might", "must", "this", "that", "these", "those"}

        # Look for commit SHAs (hexadecimal strings 6-40 chars)
        sha_pattern = r"\b[a-f0-9]{6,40}\b"
        shas = re.findall(sha_pattern, question.lower())
        
        # Simple keyword extraction
        words = re.findall(r"\b\w+\b", question.lower())
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Add SHAs as high-priority keywords
        keywords.extend(shas)

        return keywords

    def _generate_ai_answer(
        self,
        question: str,
        relevant_commits: list[CommitInfo],
        relevant_files: list[str]
    ) -> str:
        """Generate an AI-powered answer using OpenAI."""
        if not self.client:
            return self._generate_rule_based_answer(question, relevant_commits, relevant_files, "general")

        # Prepare context from relevant commits
        context_commits = []
        for commit in relevant_commits[:10]:  # Limit to avoid token limits
            context_commits.append({
                "sha": commit.sha[:8],
                "message": commit.message,
                "author": commit.author_name,
                "date": commit.timestamp.isoformat(),
                "files": [fc.path for fc in commit.files_changed]
            })

        prompt = f"""You are analyzing a codebase's git history. Answer the following question based on the commit data provided.

Question: {question}

Relevant commits:
{context_commits}

Relevant files:
{relevant_files[:20]}

Provide a clear, concise answer that explains the evolution and reasoning behind the code changes. Focus on the "why" and "how" rather than just listing what happened."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.3
            )
            return response.choices[0].message.content or "Unable to generate response"
        except Exception:
            return self._generate_rule_based_answer(question, relevant_commits, relevant_files, "general")

    def _generate_rule_based_answer(
        self,
        question: str,
        relevant_commits: list[CommitInfo],
        relevant_files: list[str],
        intent: str
    ) -> str:
        """Generate a rule-based answer when AI is not available."""
        if not relevant_commits:
            return "No relevant commits found for your query."

        if intent == "temporal":
            earliest_commit = min(relevant_commits, key=lambda c: c.timestamp)
            return f"The feature was first introduced in commit {earliest_commit.sha[:8]} on {earliest_commit.timestamp.strftime('%Y-%m-%d')} by {earliest_commit.author_name}. Commit message: '{earliest_commit.message}'"

        if intent == "ownership":
            # Find most frequent author
            author_counts = defaultdict(int)
            for commit in relevant_commits:
                author_counts[commit.author_name] += 1

            top_author = max(author_counts.items(), key=lambda x: x[1])
            return f"The primary contributor is {top_author[0]} with {top_author[1]} related commits."

        if intent == "evolution":
            commit_summary = []
            for commit in relevant_commits[:5]:
                commit_summary.append(f"• {commit.timestamp.strftime('%Y-%m-%d')}: {commit.message}")

            return "Evolution timeline:\n" + "\n".join(commit_summary)

        # General answer
        total_commits = len(relevant_commits)
        unique_authors = len(set(c.author_name for c in relevant_commits))

        return f"Found {total_commits} relevant commits by {unique_authors} authors. Most recent change was on {relevant_commits[0].timestamp.strftime('%Y-%m-%d')} with message: '{relevant_commits[0].message}'"

    def _collect_evidence(self, commits: list[CommitInfo], files: list[str]) -> list[dict[str, Any]]:
        """Collect supporting evidence for the answer."""
        evidence = []

        # Add commit evidence
        for commit in commits[:5]:
            evidence.append({
                "type": "commit",
                "sha": commit.sha,
                "message": commit.message,
                "author": commit.author_name,
                "date": commit.timestamp.isoformat(),
                "files_changed": len(commit.files_changed)
            })

        # Add file evidence
        for file_path in files[:10]:
            evidence.append({
                "type": "file",
                "path": file_path,
                "relevant": True
            })

        return evidence
