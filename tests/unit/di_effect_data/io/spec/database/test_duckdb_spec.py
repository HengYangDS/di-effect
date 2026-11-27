"""Tests for DuckDB IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.database.duckdb.sink import duckdb_sink
from di_effect_data.io.spec.database.duckdb.source import duckdb_source

# ============================================================================
# Tests
# ============================================================================


def test_duckdb_sink_sets_database() -> None:
    metadata = duckdb_sink(table="orders", database="analytics.duckdb", mode="append")
    assert metadata == {
        "sink.type": "duckdb",
        "sink.table": "orders",
        "sink.database": "analytics.duckdb",
        "sink.mode": "append",
    }


def test_duckdb_source_with_table_and_database() -> None:
    metadata = duckdb_source(table="orders", database="analytics.duckdb")
    assert metadata == {
        "source.type": "duckdb",
        "source.table": "orders",
        "source.params": {"database": "analytics.duckdb"},
    }


def test_duckdb_spec_helpers_cover_optional_paths() -> None:
    metadata = duckdb_source(table="orders", database="analytics.duckdb", params={"threads": 4})
    assert metadata["source.params"]["database"] == "analytics.duckdb"
    assert metadata["source.params"]["threads"] == 4

    metadata = duckdb_sink(
        table="orders",
        database="analytics.duckdb",
        mode="overwrite",
        params={"threads": 2},
    )
    assert metadata["sink.database"] == "analytics.duckdb"
    assert metadata["sink.params"]["threads"] == 2
