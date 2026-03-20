#!/usr/bin/env python3
"""Simple launcher for AI OS in file-only mode.

No Docker, Redis, or Vault required. Everything uses local files.
"""

import os
import sys
import subprocess
from pathlib import Path


def main():
    """Run AI OS in local file-based mode."""
    # Ensure we're in the project root
    project_root = Path(__file__).parent
    os.chdir(project_root)

    # Check if .env exists, suggest copying .env.local
    env_file = project_root / ".env"
    env_local = project_root / ".env.local"

    if not env_file.exists() and env_local.exists():
        print("=" * 60)
        print("AI OS - Simple File-Based Mode")
        print("=" * 60)
        print()
        print("No .env file found. Creating from .env.local...")
        env_file.write_text(env_local.read_text())
        print(f"✓ Created {env_file}")
        print()
        print("TIP: Edit .env to add your AI API keys (optional)")
        print("     Or install Ollama for local LLM (no API key needed)")
        print()

    # Ensure data directory exists
    data_dir = project_root / "data"
    data_dir.mkdir(exist_ok=True)

    # Print startup info
    print("=" * 60)
    print("AI OS - Starting in File-Only Mode")
    print("=" * 60)
    print()
    print("Configuration:")
    print("  - Database: SQLite (./data/ai_os.db)")
    print("  - Memory: JSON files (./data/memory/)")
    print("  - Secrets: Environment variables")
    print("  - Docker: Not needed!")
    print()
    print("URLs:")
    print("  - API: http://localhost:8000")
    print("  - Docs: http://localhost:8000/docs")
    print("  - Health: http://localhost:8000/health")
    print()
    print("Press Ctrl+C to stop")
    print("=" * 60)
    print()

    # Run uvicorn
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "ai_os.api.main:app",
            "--reload",
            "--host", "0.0.0.0",
            "--port", "8000"
        ])
    except KeyboardInterrupt:
        print("\n\nShutting down...")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
