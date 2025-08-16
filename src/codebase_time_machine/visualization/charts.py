"""Chart generation for codebase analytics."""


import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ..models import CodeComplexity, CommitInfo, OwnershipInfo


class ChartGenerator:
    """Generates various charts for codebase analytics."""

    def __init__(self) -> None:
        """Initialize the chart generator."""
        plt.style.use("default")

    def create_commit_timeline(self, commits: list[CommitInfo], output_path: str) -> str:
        """Create a timeline chart of commits over time."""
        if not commits:
            return "No commits to visualize"

        # Prepare data
        dates = [commit.timestamp for commit in commits]
        commit_counts = pd.Series(dates).dt.date.value_counts().sort_index()

        # Create plotly chart
        fig = px.line(
            x=commit_counts.index,
            y=commit_counts.values,
            title="Commit Activity Over Time",
            labels={"x": "Date", "y": "Number of Commits"}
        )

        fig.update_layout(
            xaxis_title="Date",
            yaxis_title="Commits per Day",
            template="plotly_white"
        )

        fig.write_html(output_path)
        return f"Timeline chart saved to {output_path}"

    def create_contributor_chart(self, ownership_data: list[OwnershipInfo], output_path: str) -> str:
        """Create a chart showing contributor statistics."""
        if not ownership_data:
            return "No ownership data to visualize"

        # Aggregate contributor data
        contributor_stats = {}
        for ownership in ownership_data:
            for author, lines in ownership.author_contributions.items():
                if author not in contributor_stats:
                    contributor_stats[author] = {"lines": 0, "files": 0}
                contributor_stats[author]["lines"] += lines
                contributor_stats[author]["files"] += 1

        # Create bar chart
        authors = list(contributor_stats.keys())
        lines = [stats["lines"] for stats in contributor_stats.values()]

        fig = px.bar(
            x=authors,
            y=lines,
            title="Code Contributions by Author",
            labels={"x": "Author", "y": "Lines Contributed"}
        )

        fig.update_layout(
            xaxis_title="Contributors",
            yaxis_title="Lines of Code",
            template="plotly_white",
            xaxis_tickangle=-45
        )

        fig.write_html(output_path)
        return f"Contributor chart saved to {output_path}"

    def create_complexity_evolution(
        self,
        complexity_data: list[CodeComplexity],
        output_path: str
    ) -> str:
        """Create a chart showing complexity evolution over time."""
        if not complexity_data:
            return "No complexity data to visualize"

        # Group by file path
        file_groups = {}
        for complexity in complexity_data:
            if complexity.file_path not in file_groups:
                file_groups[complexity.file_path] = []
            file_groups[complexity.file_path].append(complexity)

        # Create subplot for each file (limit to top 5 most complex files)
        sorted_files = sorted(
            file_groups.items(),
            key=lambda x: max(c.cyclomatic_complexity for c in x[1]),
            reverse=True
        )[:5]

        fig = make_subplots(
            rows=len(sorted_files),
            cols=1,
            subplot_titles=[f"Complexity: {file_path}" for file_path, _ in sorted_files],
            vertical_spacing=0.1
        )

        for i, (file_path, complexities) in enumerate(sorted_files, 1):
            complexities.sort(key=lambda x: x.timestamp)

            dates = [c.timestamp for c in complexities]
            complexity_values = [c.cyclomatic_complexity for c in complexities]

            fig.add_trace(
                go.Scatter(
                    x=dates,
                    y=complexity_values,
                    mode="lines+markers",
                    name=file_path,
                    showlegend=False
                ),
                row=i,
                col=1
            )

        fig.update_layout(
            title="Code Complexity Evolution",
            template="plotly_white",
            height=300 * len(sorted_files)
        )

        fig.write_html(output_path)
        return f"Complexity evolution chart saved to {output_path}"

    def create_file_ownership_heatmap(
        self,
        ownership_data: list[OwnershipInfo],
        output_path: str
    ) -> str:
        """Create a heatmap showing file ownership distribution."""
        if not ownership_data:
            return "No ownership data to visualize"

        # Prepare data for heatmap
        all_authors = set()
        for ownership in ownership_data:
            all_authors.update(ownership.author_contributions.keys())

        all_authors = sorted(list(all_authors))
        file_paths = [ownership.file_path for ownership in ownership_data]

        # Create matrix
        matrix = []
        for ownership in ownership_data:
            row = []
            total_lines = sum(ownership.author_contributions.values())
            for author in all_authors:
                contribution_pct = (
                    (ownership.author_contributions.get(author, 0) / total_lines) * 100
                    if total_lines > 0 else 0
                )
                row.append(contribution_pct)
            matrix.append(row)

        # Create heatmap
        fig = px.imshow(
            matrix,
            x=all_authors,
            y=file_paths,
            title="File Ownership Heatmap",
            labels={"x": "Contributors", "y": "Files", "color": "Ownership %"},
            color_continuous_scale="Viridis"
        )

        fig.update_layout(
            template="plotly_white",
            height=max(400, len(file_paths) * 20)
        )

        fig.write_html(output_path)
        return f"Ownership heatmap saved to {output_path}"

    def create_language_distribution_chart(
        self,
        language_stats: dict[str, int],
        output_path: str
    ) -> str:
        """Create a pie chart showing programming language distribution."""
        if not language_stats:
            return "No language data to visualize"

        # Filter out extensions with very few files
        filtered_stats = {k: v for k, v in language_stats.items() if v > 1}

        fig = px.pie(
            values=list(filtered_stats.values()),
            names=list(filtered_stats.keys()),
            title="Programming Language Distribution"
        )

        fig.update_layout(template="plotly_white")
        fig.write_html(output_path)
        return f"Language distribution chart saved to {output_path}"
