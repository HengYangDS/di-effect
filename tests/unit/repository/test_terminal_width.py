"""Tests that a test session renders terminal output at one width."""

# ============================================================================
# Imports
# ============================================================================

import pytest
import rich

from di_effect_cli.console import rich_print

# ============================================================================
# Test Data
# ============================================================================

SESSION_WIDTH = 240

# ============================================================================
# Tests
# ============================================================================


def test_rich_renders_at_the_session_width() -> None:
    assert rich.get_console().size.width == SESSION_WIDTH


def test_a_line_wider_than_80_columns_prints_unbroken(capsys: pytest.CaptureFixture[str]) -> None:
    line = "x" * (SESSION_WIDTH - 1)
    rich_print(line)
    assert capsys.readouterr().out == line + "\n"
