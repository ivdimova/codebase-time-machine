"""Streamlit web application for the Codebase Time Machine."""

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import streamlit as st
from rich.console import Console
from rich.text import Text

from codebase_time_machine.core.feature_mapper import FeatureMapper
from codebase_time_machine.core.git_analyzer import GitAnalyzer
from codebase_time_machine.core.ownership_tracker import OwnershipTracker
from codebase_time_machine.core.query_engine import QueryEngine
from codebase_time_machine.core.repository_summarizer import RepositorySummarizer
from codebase_time_machine.core.semantic_analyzer import SemanticAnalyzer
from codebase_time_machine.visualization.charts import ChartGenerator


def init_session_state() -> None:
    """Initialize Streamlit session state."""
    if "analysis_complete" not in st.session_state:
        st.session_state.analysis_complete = False
    if "commits_data" not in st.session_state:
        st.session_state.commits_data = []
    if "feature_evolutions" not in st.session_state:
        st.session_state.feature_evolutions = {}
    if "ownership_tracker" not in st.session_state:
        st.session_state.ownership_tracker = None
    if "git_analyzer" not in st.session_state:
        st.session_state.git_analyzer = None
    if "repo_stats" not in st.session_state:
        st.session_state.repo_stats = {}
    if "repository_summary" not in st.session_state:
        st.session_state.repository_summary = {}


def analyze_repository(repo_url: str, max_commits: int, openai_key: str) -> None:
    """Analyze a repository and store results in session state."""
    with st.spinner("Analyzing repository... This may take a few minutes."):
        try:
            # Initialize components
            git_analyzer = GitAnalyzer("")
            semantic_analyzer = SemanticAnalyzer()
            ownership_tracker = OwnershipTracker()
            feature_mapper = FeatureMapper()
            repo_summarizer = RepositorySummarizer(openai_key)
            
            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Clone repository
            status_text.text("Cloning repository...")
            progress_bar.progress(10)
            repo_path = git_analyzer.clone_repository(repo_url)
            
            # Analyze commits
            status_text.text("Analyzing git history...")
            progress_bar.progress(30)
            commits = list(git_analyzer.get_all_commits(max_commits))
            
            # Process ownership
            status_text.text("Processing ownership and complexity...")
            progress_bar.progress(50)
            for commit in commits:
                ownership_tracker.process_commit(commit)
            
            # Map features
            status_text.text("Mapping features...")
            progress_bar.progress(70)
            feature_evolutions = feature_mapper.analyze_commits(commits)
            
            # Get repository stats
            status_text.text("Generating statistics...")
            progress_bar.progress(80)
            repo_stats = git_analyzer.get_repository_stats()
            
            # Generate repository summary
            status_text.text("Analyzing repository functionality...")
            progress_bar.progress(90)
            repository_summary = repo_summarizer.analyze_repository_functionality(
                git_analyzer, commits
            )
            
            # Store in session state
            st.session_state.commits_data = commits
            st.session_state.feature_evolutions = feature_evolutions
            st.session_state.ownership_tracker = ownership_tracker
            st.session_state.git_analyzer = git_analyzer
            st.session_state.repo_stats = repo_stats
            st.session_state.repository_summary = repository_summary
            st.session_state.analysis_complete = True
            
            progress_bar.progress(100)
            status_text.text("Analysis complete!")
            
            st.success(f"Successfully analyzed {len(commits)} commits!")
            
        except Exception as e:
            st.error(f"Error analyzing repository: {str(e)}")


def display_repository_summary() -> None:
    """Display comprehensive repository summary."""
    if not st.session_state.analysis_complete:
        return
    
    st.header("📋 Repository Summary")
    
    summary_data = st.session_state.repository_summary
    
    # Main functionality summary
    st.subheader("🎯 What This Repository Does")
    st.write(summary_data.get("summary", "Repository analysis in progress..."))
    
    # Project type and purpose
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📂 Project Type")
        st.info(summary_data.get("project_type", "Unknown"))
        
        st.subheader("🎯 Main Purpose")
        st.write(summary_data.get("main_purpose", "Purpose not identified"))
    
    with col2:
        st.subheader("🧩 Key Components")
        components = summary_data.get("key_components", [])
        if components:
            for component in components:
                st.code(component, language=None)
        else:
            st.write("No key components identified")
    
    # Technology stack
    if summary_data.get("technologies"):
        st.subheader("⚙️ Technology Stack")
        technologies = summary_data["technologies"]
        
        for category, techs in technologies.items():
            if techs:
                category_display = category.replace("_", " ").title()
                st.write(f"**{category_display}:** {', '.join(techs)}")


def display_repository_overview() -> None:
    """Display repository overview statistics."""
    if not st.session_state.analysis_complete:
        return
    
    st.header("📊 Repository Statistics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Commits", 
            st.session_state.repo_stats.get("total_commits", 0)
        )
    
    with col2:
        st.metric(
            "Contributors", 
            st.session_state.repo_stats.get("contributors", 0)
        )
    
    with col3:
        st.metric(
            "Repository Age", 
            f"{st.session_state.repo_stats.get('repository_age_days', 0)} days"
        )
    
    with col4:
        st.metric(
            "Features Detected", 
            len(st.session_state.feature_evolutions)
        )


def display_feature_evolution() -> None:
    """Display feature evolution analysis."""
    if not st.session_state.analysis_complete:
        return
    
    st.header("🎯 Feature Evolution")
    
    if not st.session_state.feature_evolutions:
        st.info("No features detected in the repository.")
        return
    
    # Feature selection
    feature_names = list(st.session_state.feature_evolutions.keys())
    selected_feature = st.selectbox("Select a feature to explore:", feature_names)
    
    if selected_feature:
        evolution = st.session_state.feature_evolutions[selected_feature]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"{selected_feature.title()} Evolution")
            st.write(f"**Status:** {evolution.current_status}")
            st.write(f"**First Introduced:** {evolution.introduction_date.strftime('%Y-%m-%d')}")
            st.write(f"**Total Commits:** {len(evolution.related_commits)}")
            st.write(f"**Key Files:** {len(evolution.key_files)}")
        
        with col2:
            st.subheader("Key Files")
            for file_path in evolution.key_files[:10]:
                st.code(file_path, language=None)
        
        # Major changes timeline
        if evolution.major_changes:
            st.subheader("Major Changes Timeline")
            for change in evolution.major_changes[:5]:
                with st.expander(f"{change['timestamp'][:10]} - {change['impact'].upper()}"):
                    st.write(f"**Commit:** {change['commit_sha'][:8]}")
                    st.write(f"**Message:** {change['message']}")
                    st.write(f"**Files Affected:** {change['files_affected']}")
                    st.write(f"**Lines Changed:** {change['lines_changed']}")


def display_interactive_query() -> None:
    """Display interactive query interface."""
    if not st.session_state.analysis_complete:
        return
    
    st.header("💬 Ask Questions About the Codebase")
    
    # Example queries
    st.subheader("Example Questions")
    examples = [
        "When was authentication first introduced?",
        "Who are the main contributors to the payment module?",
        "How did the API evolve over time?",
        "What were the major refactoring efforts?",
        "Why was this architectural pattern introduced?"
    ]
    
    selected_example = st.selectbox("Try an example question:", [""] + examples)
    
    # Query input
    user_question = st.text_input(
        "Ask your question:",
        value=selected_example if selected_example else "",
        placeholder="e.g., How did the authentication system evolve?"
    )
    
    # Use OpenAI key from environment only
    openai_key = os.getenv("OPENAI_API_KEY")
    
    if st.button("Ask Question") and user_question:
        with st.spinner("Analyzing question..."):
            query_engine = QueryEngine(openai_key if openai_key else None)
            query_engine.load_data(st.session_state.commits_data, {})
            
            result = query_engine.query(user_question)
            
            # Display result
            st.subheader("Answer")
            st.write(result.answer)
            
            # Display metadata
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Confidence", f"{result.confidence:.1%}")
            with col2:
                st.metric("Relevant Commits", len(result.relevant_commits))
            
            # Show relevant commits
            if result.relevant_commits:
                st.subheader("Most Relevant Commits")
                for sha in result.relevant_commits[:5]:
                    commit = next((c for c in st.session_state.commits_data if c.sha == sha), None)
                    if commit:
                        with st.expander(f"{sha[:8]} - {commit.message[:60]}..."):
                            st.write(f"**Author:** {commit.author_name}")
                            st.write(f"**Date:** {commit.timestamp.strftime('%Y-%m-%d %H:%M')}")
                            st.write(f"**Files Changed:** {len(commit.files_changed)}")
                            st.code(commit.message, language=None)


def display_visualizations() -> None:
    """Display interactive visualizations."""
    if not st.session_state.analysis_complete:
        return
    
    st.header("📈 Visualizations")
    
    # Create temporary directory for charts
    temp_dir = Path(tempfile.mkdtemp())
    chart_generator = ChartGenerator()
    
    tab1, tab2, tab3 = st.tabs(["Commit Timeline", "Language Distribution", "Recent Activity"])
    
    with tab1:
        st.subheader("Commit Activity Over Time")
        timeline_path = temp_dir / "timeline.html"
        chart_generator.create_commit_timeline(
            st.session_state.commits_data,
            str(timeline_path)
        )
        
        if timeline_path.exists():
            with open(timeline_path, "r") as f:
                st.components.v1.html(f.read(), height=500)
    
    with tab2:
        st.subheader("Programming Language Distribution")
        lang_path = temp_dir / "languages.html"
        chart_generator.create_language_distribution_chart(
            st.session_state.repo_stats.get("file_extensions", {}),
            str(lang_path)
        )
        
        if lang_path.exists():
            with open(lang_path, "r") as f:
                st.components.v1.html(f.read(), height=500)
    
    with tab3:
        st.subheader("Recent Commits")
        recent_commits = sorted(
            st.session_state.commits_data,
            key=lambda c: c.timestamp,
            reverse=True
        )[:10]
        
        for commit in recent_commits:
            with st.expander(f"{commit.timestamp.strftime('%Y-%m-%d')} - {commit.message[:50]}..."):
                st.write(f"**Author:** {commit.author_name}")
                st.write(f"**SHA:** {commit.sha[:8]}")
                st.write(f"**Files Changed:** {len(commit.files_changed)}")
                if commit.files_changed:
                    st.write("**Modified Files:**")
                    for fc in commit.files_changed[:5]:
                        st.code(f"{fc.change_type}: {fc.path}", language=None)


def main() -> None:
    """Main Streamlit application."""
    st.set_page_config(
        page_title="Codebase Time Machine",
        page_icon="🕐",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    init_session_state()
    
    # Header
    st.title("🕐 Codebase Time Machine")
    st.markdown("Navigate any codebase through time, understanding evolution of features and architectural decisions.")
    
    # Sidebar for repository input
    with st.sidebar:
        st.header("Repository Analysis")
        
        repo_url = st.text_input(
            "GitHub Repository URL:",
            placeholder="https://github.com/username/repository",
            help="Enter a public GitHub repository URL to analyze"
        )
        
        max_commits = st.slider(
            "Maximum Commits to Analyze:",
            min_value=50,
            max_value=2000,
            value=500,
            step=50,
            help="Limit analysis to recent commits for faster processing"
        )
        
        # Get OpenAI key from environment only
        openai_key = os.getenv("OPENAI_API_KEY")
        
        if openai_key:
            st.success("✅ OpenAI API Key detected - enhanced analysis enabled")
        else:
            st.info("ℹ️ Using rule-based analysis (set OPENAI_API_KEY env var for AI enhancement)")
        
        if st.button("🚀 Analyze Repository", type="primary"):
            if repo_url:
                analyze_repository(repo_url, max_commits, openai_key)
            else:
                st.error("Please enter a repository URL")
        
        # Show analysis status
        if st.session_state.analysis_complete:
            st.success("✅ Analysis Complete!")
            if st.button("🔄 Reset Analysis"):
                for key in ["analysis_complete", "commits_data", "feature_evolutions", 
                           "ownership_tracker", "git_analyzer", "repo_stats", "repository_summary"]:
                    if key in st.session_state:
                        del st.session_state[key]
                st.rerun()
    
    # Main content area
    if st.session_state.analysis_complete:
        # Repository summary (new!)
        display_repository_summary()
        
        st.divider()
        
        # Repository overview stats
        display_repository_overview()
        
        st.divider()
        
        # Create tabs for different sections
        tab1, tab2, tab3 = st.tabs(["🎯 Features", "💬 Query", "📈 Visualizations"])
        
        with tab1:
            display_feature_evolution()
        
        with tab2:
            display_interactive_query()
        
        with tab3:
            display_visualizations()
    
    else:
        # Welcome screen
        st.markdown("""
        ## Welcome to the Codebase Time Machine! 
        
        This tool helps you understand how any codebase evolved over time by analyzing its git history.
        
        ### What you can do:
        
        🕐 **Time Travel** - Explore complete git history of any repository  
        🧠 **Understand Changes** - Get semantic analysis of code evolution  
        💬 **Ask Questions** - Natural language queries about code decisions  
        📊 **Visualize Trends** - Interactive charts showing ownership and complexity  
        🔗 **Map Features** - Link commits to business features automatically  
        
        ### Getting Started:
        
        1. Enter a GitHub repository URL in the sidebar
        2. Optionally add your OpenAI API key for enhanced analysis
        3. Click "Analyze Repository" and wait for processing
        4. Explore the results in the tabs above!
        
        ### Example Repositories to Try:
        
        - `https://github.com/psf/requests` - Popular HTTP library
        - `https://github.com/pallets/flask` - Web framework
        - `https://github.com/django/django` - Web framework (warning: large!)
        """)


if __name__ == "__main__":
    main()