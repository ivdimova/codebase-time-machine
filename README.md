# Codebase Time Machine

Navigate any codebase through time, understanding evolution of features and architectural decisions.

## Features

- Time Travel: Clone and analyze git repository history  
- Semantic Understanding: AI-powered analysis of code changes
- Natural Language Queries: Ask questions about code evolution
- Rich Visualizations: Interactive charts and timelines
- Feature Mapping: Link commits to business features

## Installation

```bash
uv sync
```

## Usage

### Web Interface (Recommended)

```bash
# Launch the web application
python run_webapp.py

# Or with UV
uv run streamlit run src/codebase_time_machine/web_app.py
```

Then open http://localhost:8501 in your browser and enter a GitHub repository URL!

### Command Line Interface

```bash
# Analyze repository
ctm analyze https://github.com/username/repository

# Ask questions
ctm query ./repo "How did authentication evolve?"

# Generate charts
ctm visualize ./repo --output ./charts
```