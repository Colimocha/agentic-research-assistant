"""Unit tests for the agent's custom tool logic.

These run without an API key — they exercise the plain implementation functions
behind the ``@beta_tool`` wrappers.
"""

import importlib

import pytest


@pytest.fixture()
def tools(tmp_path, monkeypatch):
    """Load the tools module with the notebook redirected to a temp file."""
    from src import tools as tools_module

    monkeypatch.setattr(tools_module, "NOTES_PATH", tmp_path / "notes.md")
    return tools_module


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("2 + 2", "2 + 2 = 4"),
        ("3 * (4 + 2) ** 2", "3 * (4 + 2) ** 2 = 108"),
        ("10 / 4", "10 / 4 = 2.5"),
        ("-5 + 3", "-5 + 3 = -2"),
    ],
)
def test_calculate_valid(tools, expression, expected):
    assert tools._calculate(expression) == expected


def test_calculate_rejects_code_injection(tools):
    # A name/call that isn't arithmetic must be refused, not executed.
    result = tools._calculate("__import__('os').system('echo hacked')")
    assert result.startswith("Error evaluating")


def test_calculate_handles_divide_by_zero(tools):
    assert "Error evaluating" in tools._calculate("1 / 0")


def test_notes_roundtrip(tools):
    assert tools._read_notes() == "The notebook is empty."
    tools._save_note("Costco's fiscal year ends in late August.")
    tools._save_note("DCF uses a discount rate (WACC).")
    assert tools._count_notes() == 2
    notes = tools._read_notes()
    assert "Costco" in notes and "DCF" in notes


def test_save_note_rejects_empty(tools):
    assert tools._save_note("   ") == "Refused to save an empty note."
    assert tools._count_notes() == 0
