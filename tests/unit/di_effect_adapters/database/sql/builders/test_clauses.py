"""Tests for SQL clause builders."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_comparison
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.clauses import build_where_in
from di_effect_adapters.database.sql.builders.clauses import build_where_like
from di_effect_adapters.database.sql.builders.statements import build_select_sql

# ============================================================================
# Tests
# ============================================================================


def test_append_where_clause_with_in_list() -> None:
    base = build_select_sql("dag_run", ["id", "run_id"])
    clauses = [
        build_where_equal("dag_id", placeholder="?"),
        build_where_in("state", 2, placeholder="?"),
    ]
    sql = append_where_clause(base, clauses)

    assert sql == "SELECT id, run_id FROM dag_run WHERE dag_id = ? AND state IN (?, ?)"


def test_build_where_like() -> None:
    assert build_where_like("logical_date", placeholder="?") == "logical_date LIKE ?"


def test_build_where_comparison() -> None:
    clause = build_where_comparison("order_id", ">", placeholder=":min_id")

    assert clause == "order_id > :min_id"


def test_build_where_clause_requires_clauses() -> None:
    assert append_where_clause("SELECT 1", []) == "SELECT 1"

    try:
        build_where_clause([])
    except ValueError as exc:
        assert "clauses must not be empty" in str(exc)
    else:
        raise AssertionError("expected ValueError for empty clauses")


def test_build_where_in_rejects_non_positive_count() -> None:
    try:
        build_where_in("state", 0)
    except ValueError as exc:
        assert "placeholder count" in str(exc)
    else:
        raise AssertionError("expected ValueError for non-positive count")


def test_build_where_comparison_rejects_operator() -> None:
    try:
        build_where_comparison("order_id", "~~")
    except ValueError as exc:
        assert "comparison operator" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid operator")
