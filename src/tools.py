"""Custom tools the research agent can call.

Each function decorated with ``@beta_tool`` becomes a tool Claude can invoke.
The docstring and type hints are turned into the tool's JSON schema
automatically, so keep them accurate — the model reads them to decide when and
how to call each tool.

Each tool is a thin ``@beta_tool`` wrapper over a plain implementation function
(``_calculate`` etc.). The split keeps the core logic unit-testable without
depending on the decorator or a live API key.
"""

from __future__ import annotations

import ast
import operator
from pathlib import Path

from anthropic import beta_tool

# A small append-only notebook the agent uses as durable memory across turns.
NOTES_PATH = Path(__file__).resolve().parent.parent / "agent_notes.md"

# Whitelisted operators for the calculator. We deliberately do NOT use eval();
# instead we walk the parsed AST and only allow arithmetic nodes. This keeps a
# model-supplied string from executing arbitrary Python.
_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_node(node: ast.AST) -> float:
    """Recursively evaluate a whitelisted arithmetic AST node."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise ValueError(f"Unsupported constant: {node.value!r}")
    if isinstance(node, ast.BinOp):
        op = _ALLOWED_OPERATORS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported operator: {type(node.op).__name__}")
        return op(_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp):
        op = _ALLOWED_OPERATORS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
        return op(_eval_node(node.operand))
    raise ValueError(f"Unsupported expression element: {type(node).__name__}")


def _calculate(expression: str) -> str:
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_node(tree.body)
        return f"{expression} = {result}"
    except (SyntaxError, ValueError, ZeroDivisionError) as exc:
        return f"Error evaluating '{expression}': {exc}"


def _count_notes() -> int:
    if not NOTES_PATH.exists():
        return 0
    return sum(1 for line in NOTES_PATH.read_text(encoding="utf-8").splitlines() if line.strip())


def _save_note(note: str) -> str:
    note = note.strip()
    if not note:
        return "Refused to save an empty note."
    with NOTES_PATH.open("a", encoding="utf-8") as fh:
        fh.write(f"- {note}\n")
    return f"Saved note. The notebook now has {_count_notes()} note(s)."


def _read_notes() -> str:
    if not NOTES_PATH.exists():
        return "The notebook is empty."
    content = NOTES_PATH.read_text(encoding="utf-8").strip()
    return content or "The notebook is empty."


@beta_tool
def calculate(expression: str) -> str:
    """Evaluate a basic arithmetic expression and return the result.

    Use this for exact arithmetic instead of doing mental math. Supports
    +, -, *, /, //, %, ** and parentheses.

    Args:
        expression: An arithmetic expression, e.g. "3 * (4 + 2) ** 2".
    """
    return _calculate(expression)


@beta_tool
def save_note(note: str) -> str:
    """Append a short note to the agent's persistent notebook.

    Use this to record a finding, decision, or fact worth remembering across
    turns and future sessions. Keep each note to one or two sentences.

    Args:
        note: The text to remember.
    """
    return _save_note(note)


@beta_tool
def read_notes() -> str:
    """Read back every note saved so far in the agent's notebook.

    Use this at the start of a task to recall relevant prior context before
    deciding what to do.
    """
    return _read_notes()


# The tools exposed to the agent. Server-side tools (like web search) are added
# in agent.py as raw dicts, since they run on Anthropic's infrastructure and
# have no local function to implement.
CUSTOM_TOOLS = [calculate, save_note, read_notes]
