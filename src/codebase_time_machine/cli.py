"""Command-line interface for the Codebase Time Machine."""

from datetime import datetime
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from .core.feature_mapper import FeatureMapper
from .core.git_analyzer import GitAnalyzer
from .core.ownership_tracker import OwnershipTracker
from .core.query_engine import QueryEngine
from .core.semantic_analyzer import SemanticAnalyzer
from .visualization.charts import ChartGenerator

console = Console()


@click.group()
@click.version_option()
def main() -> None:
    """Codebase Time Machine - Navigate code evolution through git history."""


@main.command()
@click.argument("repository_url")
@click.option("--output-dir", "-o", default="./ctm_analysis", help="Output directory for analysis")
@click.option("--max-commits", "-m", default=1000, help="Maximum number of commits to analyze")
@click.option("--openai-key", envvar="OPENAI_API_KEY", help="OpenAI API key for enhanced analysis")
def analyze(repository_url: str, output_dir: str, max_commits: int, openai_key: str | None) -> None:
    """Analyze a repository's evolution and generate comprehensive reports."""

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # Initialize components
        task = progress.add_task("Initializing components...", total=None)
        git_analyzer = GitAnalyzer("")
        semantic_analyzer = SemanticAnalyzer()
        ownership_tracker = OwnershipTracker()
        query_engine = QueryEngine(openai_key)
        feature_mapper = FeatureMapper()
        chart_generator = ChartGenerator()

        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)

        progress.update(task, description="Cloning repository...")

        # Clone repository
        repo_path = git_analyzer.clone_repository(repository_url)
        console.print(f"[green]Repository cloned to: {repo_path}")

        progress.update(task, description="Analyzing git history...")

        # Analyze commits
        commits = list(git_analyzer.get_all_commits(max_commits))
        console.print(f"[blue]Found {len(commits)} commits to analyze")

        progress.update(task, description="Processing ownership and complexity...")

        # Process ownership and complexity
        for commit in commits:
            ownership_tracker.process_commit(commit)

        progress.update(task, description="Mapping features...")

        # Map features
        feature_evolutions = feature_mapper.analyze_commits(commits)

        progress.update(task, description="Generating visualizations...")

        # Generate charts
        chart_generator.create_commit_timeline(
            commits,
            str(output_path / "commit_timeline.html")
        )

        # Get repository stats
        repo_stats = git_analyzer.get_repository_stats()

        progress.update(task, description="Creating summary report...")

        # Generate summary report
        _generate_summary_report(
            commits, feature_evolutions, repo_stats, output_path
        )

        progress.remove_task(task)

    console.print(Panel(
        f"[green]Analysis complete![/green]\n\n"
        f"📊 Reports generated in: {output_dir}\n"
        f"📈 Analyzed {len(commits)} commits\n"
        f"🎯 Detected {len(feature_evolutions)} features\n"
        f"👥 {repo_stats['contributors']} contributors found",
        title="Analysis Complete",
        border_style="green"
    ))


@main.command()
@click.argument("repository_path")
@click.argument("question")
@click.option("--openai-key", envvar="OPENAI_API_KEY", help="OpenAI API key for enhanced analysis")
def query(repository_path: str, question: str, openai_key: str | None) -> None:
    """Ask a natural language question about a repository's evolution."""

    with console.status("Analyzing repository..."):
        git_analyzer = GitAnalyzer("")
        git_analyzer.open_repository(repository_path)

        commits = list(git_analyzer.get_all_commits(500))  # Limit for faster queries

        query_engine = QueryEngine(openai_key)
        query_engine.load_data(commits, {})

        result = query_engine.query(question)

    # Display result
    console.print(Panel(
        f"[bold blue]Q:[/bold blue] {result.query}\n\n"
        f"[bold green]A:[/bold green] {result.answer}\n\n"
        f"[dim]Confidence: {result.confidence:.1%}\n"
        f"Relevant commits: {len(result.relevant_commits)}\n"
        f"Relevant files: {len(result.relevant_files)}[/dim]",
        title="Query Result",
        border_style="blue"
    ))

    if result.relevant_commits:
        console.print("\n[bold]Most relevant commits:[/bold]")
        for sha in result.relevant_commits[:5]:
            commit = next((c for c in commits if c.sha == sha), None)
            if commit:
                console.print(f"• {sha[:8]} - {commit.message[:60]}...")


@main.command()
@click.argument("repository_path")
@click.option("--file-path", "-f", help="Analyze specific file")
@click.option("--author", "-a", help="Filter by author")
@click.option("--since", "-s", help="Analyze commits since date (YYYY-MM-DD)")
def history(repository_path: str, file_path: str | None, author: str | None, since: str | None) -> None:
    """Show detailed history analysis for a repository or specific file."""

    git_analyzer = GitAnalyzer("")
    git_analyzer.open_repository(repository_path)

    if file_path:
        commits = list(git_analyzer.get_commits_for_file(file_path))
        console.print(f"[blue]History for file: {file_path}")
    else:
        commits = list(git_analyzer.get_all_commits(100))
        console.print("[blue]Repository history")

    # Filter by author if specified
    if author:
        commits = [c for c in commits if author.lower() in c.author_name.lower()]

    # Filter by date if specified
    if since:
        try:
            since_date = datetime.strptime(since, "%Y-%m-%d")
            commits = [c for c in commits if c.timestamp >= since_date]
        except ValueError:
            console.print("[red]Invalid date format. Use YYYY-MM-DD")
            return

    # Display results in a table
    table = Table(title="Commit History")
    table.add_column("SHA", style="cyan", no_wrap=True)
    table.add_column("Date", style="green")
    table.add_column("Author", style="yellow")
    table.add_column("Message", style="white")
    table.add_column("Files", justify="right", style="magenta")

    for commit in commits[:20]:
        table.add_row(
            commit.sha[:8],
            commit.timestamp.strftime("%Y-%m-%d"),
            commit.author_name,
            commit.message[:50] + "..." if len(commit.message) > 50 else commit.message,
            str(len(commit.files_changed))
        )

    console.print(table)


@main.command()
@click.argument("repository_path")
@click.option("--output", "-o", default="./charts", help="Output directory for charts")
def visualize(repository_path: str, output: str) -> None:
    """Generate visualizations for repository analysis."""

    output_path = Path(output)
    output_path.mkdir(exist_ok=True)

    with console.status("Generating visualizations..."):
        git_analyzer = GitAnalyzer("")
        git_analyzer.open_repository(repository_path)
        ownership_tracker = OwnershipTracker()
        chart_generator = ChartGenerator()

        # Load data
        commits = list(git_analyzer.get_all_commits(500))
        for commit in commits:
            ownership_tracker.process_commit(commit)

        # Generate charts
        chart_generator.create_commit_timeline(
            commits,
            str(output_path / "timeline.html")
        )

        repo_stats = git_analyzer.get_repository_stats()
        chart_generator.create_language_distribution_chart(
            repo_stats["file_extensions"],
            str(output_path / "languages.html")
        )

    console.print(f"[green]Charts generated in: {output}")


def _generate_summary_report(
    commits: list,
    feature_evolutions: dict,
    repo_stats: dict,
    output_path: Path
) -> None:
    """Generate a comprehensive summary report."""
    report_content = f"""# Codebase Time Machine Analysis Report

## Repository Overview
- **Total Commits**: {len(commits)}
- **Contributors**: {repo_stats['contributors']}
- **Repository Age**: {repo_stats['repository_age_days']} days
- **File Types**: {', '.join(repo_stats['file_extensions'].keys())}

## Feature Evolution Summary
"""

    for feature_name, evolution in feature_evolutions.items():
        report_content += f"""
### {feature_name.title()}
- **Status**: {evolution.current_status}
- **First Introduced**: {evolution.introduction_date.strftime('%Y-%m-%d')}
- **Total Commits**: {len(evolution.related_commits)}
- **Key Files**: {len(evolution.key_files)}
- **Major Changes**: {len(evolution.major_changes)}
"""

    report_content += """
## Recent Activity
"""

    for commit in commits[:10]:
        report_content += f"- **{commit.timestamp.strftime('%Y-%m-%d')}**: {commit.message} ({commit.author_name})\n"

    # Write report
    with open(output_path / "analysis_report.md", "w") as f:
        f.write(report_content)


if __name__ == "__main__":
    main()
