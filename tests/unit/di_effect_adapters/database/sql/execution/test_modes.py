"""Tests for SQL execution modes."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sql.execution.modes import resolve_sql_mode
from di_effect_adapters.database.sql.keys import SQL_MODE

# ============================================================================
# Tests
# ============================================================================


def test_resolve_sql_mode_defaults_to_fetch() -> None:
    assert resolve_sql_mode() == "fetch"


def test_resolve_sql_mode_from_metadata() -> None:
    assert resolve_sql_mode({SQL_MODE: "Execute"}) == "execute"


def test_resolve_sql_mode_override() -> None:
    assert resolve_sql_mode({SQL_MODE: "fetch"}, mode="execute") == "execute"


def test_resolve_sql_mode_rejects_invalid() -> None:
    with pytest.raises(ValueError):
        resolve_sql_mode({SQL_MODE: "invalid"})
