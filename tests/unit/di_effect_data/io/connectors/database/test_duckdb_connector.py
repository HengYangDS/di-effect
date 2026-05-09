"""Tests for DuckDB IO connectors."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

import pytest

from di_effect_data.io.connectors.database.duckdb.sink import write_duckdb_sink
from di_effect_data.io.connectors.database.duckdb.source import read_duckdb_source
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Tests
# ============================================================================


def test_duckdb_roundtrip_with_sqlite_stub(tmp_path: Path) -> None:
    import sqlite3

    def _fake_duckdb_connection(path: str, module: object = None, **_kwargs: object) -> object:
        return sqlite3.connect(path, isolation_level=None)

    db_path = tmp_path / 'duck.db'
    rows = [{'order_id': 1, 'amount': 10.0}, {'order_id': 2, 'amount': 12.5}]

    written = write_duckdb_sink(
        {
            'sink.type': 'duckdb',
            'sink.table': 'orders',
            'sink.database': str(db_path),
            'sink.mode': 'overwrite',
        },
        rows,
        connection_factory=_fake_duckdb_connection,
    )
    assert written == 2

    result = read_duckdb_source(
        {
            'source.type': 'duckdb',
            'source.table': 'orders',
            'source.params': {'database': str(db_path)},
        },
        connection_factory=_fake_duckdb_connection,
    )
    assert result[0]['order_id'] == 1


def test_read_duckdb_source_requires_table_or_sql() -> None:
    pattern = re.escape(f'source.table or {RESOURCE_URI}')
    with pytest.raises(ValueError, match=pattern):
        read_duckdb_source({'source.type': 'duckdb', 'source.params': {'database': ':memory:'}})


def test_write_duckdb_sink_rejects_invalid_table() -> None:
    with pytest.raises(ValueError, match='sink.table'):
        write_duckdb_sink({'sink.table': 'bad-table'}, [{'order_id': 1}])


def test_write_duckdb_sink_rejects_invalid_columns() -> None:
    with pytest.raises(ValueError, match='sink.columns'):
        write_duckdb_sink(
            {
                'sink.table': 'orders',
                'sink.database': ':memory:',
            },
            [{'bad-column': 1}],
        )
