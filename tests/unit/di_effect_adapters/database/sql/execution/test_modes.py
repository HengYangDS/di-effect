"""Tests for SQL execution modes."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sql.execution.modes import resolve_sql_mode
from di_effect_adapters.database.sql.keys import SQL_MODE

# ============================================================================
# Test Data
# ============================================================================

MODE_MESSAGE = f"{SQL_MODE} must be execute or extract"

# ============================================================================
# Tests
# ============================================================================


def test_resolve_sql_mode_defaults_to_extract() -> None:
    assert resolve_sql_mode() == "extract"


def test_resolve_sql_mode_reads_extract() -> None:
    assert resolve_sql_mode({SQL_MODE: "Extract"}) == "extract"


def test_resolve_sql_mode_from_metadata() -> None:
    assert resolve_sql_mode({SQL_MODE: "Execute"}) == "execute"


def test_resolve_sql_mode_override() -> None:
    assert resolve_sql_mode({SQL_MODE: "extract"}, mode="execute") == "execute"


@pytest.mark.parametrize("value", ["fetch", "invalid"])
def test_resolve_sql_mode_refuses_other_values(value: str) -> None:
    with pytest.raises(ValueError, match=MODE_MESSAGE):
        resolve_sql_mode({SQL_MODE: value})
