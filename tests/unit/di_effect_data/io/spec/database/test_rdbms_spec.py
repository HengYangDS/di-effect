"""Tests for RDBMS IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.database.rdbms.sink import rdbms_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source

# ============================================================================
# Tests
# ============================================================================


def test_rdbms_source_with_table_and_database() -> None:
    metadata = rdbms_source(table='orders', database='orders.db')
    assert metadata == {
        'source.type': 'rdbms',
        'source.table': 'orders',
        'source.params': {'database': 'orders.db'},
    }


def test_rdbms_sink_with_mode_and_uri() -> None:
    metadata = rdbms_sink(
        table='orders',
        uri='mysql://user@localhost/db',
        mode='append',
        database='orders.db',
    )
    assert metadata == {
        'sink.type': 'rdbms',
        'sink.table': 'orders',
        'sink.uri': 'mysql://user@localhost/db',
        'sink.mode': 'append',
        'sink.params': {'database': 'orders.db'},
    }


def test_rdbms_spec_helpers_cover_optional_paths() -> None:
    metadata = rdbms_source(
        table='orders',
        uri='postgres://user@localhost/db',
        database='analytics',
        params={'ssl': True},
    )
    assert metadata['source.uri'] == 'postgres://user@localhost/db'
    assert metadata['source.params']['database'] == 'analytics'
    assert metadata['source.params']['ssl'] is True

    metadata = rdbms_sink(
        table='orders',
        uri='postgres://user@localhost/db',
        mode='overwrite',
        database='analytics',
        params={'ssl': True},
    )
    assert metadata['sink.mode'] == 'overwrite'
    assert metadata['sink.params']['ssl'] is True
