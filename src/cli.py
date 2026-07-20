"""A minimal terminal chat interface for the research agent.

Run with:  python -m src.cli
"""

from __future__ import annotations

import sys

from .agent import ResearchAgent


def main() -> None:
    print("Agentic Research Assistant  (type 'exit' to quit)\n")
    agent = ResearchAgent()

    while True:
        try:
            user_input = input("you › ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break

        # Stream the answer token-by-token for a live feel.
        print("\nagent › ", end="", flush=True)
        for chunk in agent.stream(user_input):
            print(chunk, end="", flush=True)
        print("\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - surface a friendly message in the CLI
        print(f"\nError: {exc}", file=sys.stderr)
        sys.exit(1)
