#!/usr/bin/env python3
"""Launch script for the Codebase Time Machine web application."""

import subprocess
import sys
from pathlib import Path

def main() -> None:
    """Launch the Streamlit web application."""
    # Get the path to the web app
    app_path = Path(__file__).parent / "src" / "codebase_time_machine" / "web_app.py"
    
    # Launch Streamlit
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path)]
    
    print("🕐 Starting Codebase Time Machine Web App...")
    print("🌐 Opening browser at http://localhost:8501")
    print("🛑 Press Ctrl+C to stop the server")
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error launching app: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()