"""Tests that a test session renders terminal output at one width."""

# ============================================================================
# Imports
# ============================================================================

import tomllib

import pytest
import rich

from di_effect_cli.console import rich_print
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

SESSION_WIDTH = 240
PYTEST_SETTINGS = repository_root() / ".config" / "checks" / "pytest" / "pytest.toml"

# ============================================================================
# Tests
# ============================================================================


def test_pytest_settings_set_the_session_width() -> None:
    settings = tomllib.loads(PYTEST_SETTINGS.read_text(encoding="utf-8"))
    assert f"COLUMNS={SESSION_WIDTH}" in settings["pytest"]["env"]


def test_rich_renders_at_the_session_width() -> None:
    assert rich.get_console().size.width == SESSION_WIDTH


def test_a_line_wider_than_80_columns_prints_unbroken(capsys: pytest.CaptureFixture[str]) -> None:
    line = "x" * (SESSION_WIDTH - 1)
    rich_print(line)
    assert capsys.readouterr().out == line + "\n"
