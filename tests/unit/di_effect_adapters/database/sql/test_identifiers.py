"""Tests for SQL identifier validation."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier

# ============================================================================
# Tests
# ============================================================================


def test_normalize_identifier_accepts_dotted_names() -> None:
    assert normalize_identifier("schema.table") == "schema.table"
    assert normalize_identifier("a.b.c") == "a.b.c"


def test_normalize_identifier_rejects_backslash() -> None:
    with pytest.raises(ValueError, match="identifier"):
        normalize_identifier("a\\bx")
