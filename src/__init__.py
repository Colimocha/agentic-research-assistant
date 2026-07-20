"""Agentic Research Assistant package."""

from pathlib import Path

# Load variables from a local .env file (e.g. ANTHROPIC_API_KEY) as soon as the
# package is imported, so both the CLI and the web app pick up the key without
# the user having to `export` it manually. A real environment variable always
# wins over the .env file.
try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # python-dotenv is optional; export the var manually instead
    pass

from .agent import ResearchAgent

__all__ = ["ResearchAgent"]
