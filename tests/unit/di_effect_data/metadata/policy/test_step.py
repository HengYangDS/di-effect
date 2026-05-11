"""Tests for step-level metadata policy semantics."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.validation.workflow import validate_metadata

# ============================================================================
# Test Data
# ============================================================================

SQL_RESOURCE_URI = 'res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1'
DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Private Helpers
# ============================================================================


def _validate_step_metadata(payload: Dict[str, object]) -> List[ValidationIssue]:
    return validate_metadata(
        payload,
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )


def _assert_step_metadata_messages(
    payload: Dict[str, object],
    expected: List[str],
) -> None:
    messages = [issue.message for issue in _validate_step_metadata(payload)]
    for message in expected:
        assert any(message in text for text in messages)


def _assert_step_metadata_ok(payload: Dict[str, object]) -> None:
    assert _validate_step_metadata(payload) == []


# ============================================================================
# Tests
# ============================================================================


def test_validate_step_semantics_sql_ddb_cache_obs() -> None:
    issues = validate_metadata(
        {
            SQL_DIALECT: 'postgres',
            SQL_MODE: 'extract',
            DDB_TARGET_TABLE: 'orders',
            'cache.ttl_s': 0,
            'obs.volume.min': 10,
            'obs.volume.max': 5,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    messages = [issue.message for issue in issues]
    assert any('resource.uri is required for SQL steps' in msg for msg in messages)
    assert any(f'{SQL_MODE} requires {RESOURCE_URI}' in msg for msg in messages)
    assert any(
        f'{RESOURCE_URI} is required when {DDB_TARGET_TABLE} is set' in msg for msg in messages
    )
    assert any('cache.ttl_s must be positive' in msg for msg in messages)
    assert any('obs.volume.min cannot exceed obs.volume.max' in msg for msg in messages)

    issues = validate_metadata(
        {
            SQL_DIALECT: 'postgres',
            DDB_TARGET_TABLE: 'orders',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    messages = [issue.message for issue in issues]
    assert any(f'{RESOURCE_URI} is required for SQL steps' in msg for msg in messages)
    assert any(
        f'{RESOURCE_URI} is required when {DDB_TARGET_TABLE} is set' in msg for msg in messages
    )

    issues = validate_metadata(
        {
            RESOURCE_URI: DDB_RESOURCE_URI,
            RESOURCE_TYPE: 'ddb',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any(
        f'{DDB_TARGET_TABLE} is required when {RESOURCE_URI} is set' in issue.message
        for issue in issues
    )

    issues = validate_metadata(
        {
            RESOURCE_URI: SQL_RESOURCE_URI,
            RESOURCE_TYPE: 'sql',
            SQL_DIALECT: 'postgres',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert issues == []

    issues = validate_metadata(
        {
            RESOURCE_URI: '/tmp/orders.sql',
            SQL_DIALECT: 'postgres',
            SQL_MODE: 'extract',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any(f'{RESOURCE_URI} must be a res:// URI' in issue.message for issue in issues)

    issues = validate_metadata(
        {
            RESOURCE_URI: DDB_RESOURCE_URI,
            RESOURCE_TYPE: 'ddb',
            DDB_TARGET_TABLE: 'orders',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert issues == []

    issues = validate_metadata(
        {
            SQL_MODE: 'extract',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any(f'{SQL_MODE} requires {RESOURCE_URI}' in issue.message for issue in issues)


def test_validate_step_semantics_source_and_sink_requirements() -> None:
    error_cases = [
        (
            {'source.path': '/data/orders.csv', 'sink.path': '/data/out.csv'},
            ['source.type is required', 'sink.type is required'],
        ),
        ({'source.type': 'rdbms'}, [f'source.table or {RESOURCE_URI} is required']),
        ({'source.type': 'duckdb'}, [f'source.table or {RESOURCE_URI} is required']),
        ({'source.type': 'dolphindb'}, [f'{RESOURCE_URI} is required']),
        ({'source.type': 'file'}, ['source.path is required']),
        (
            {'source.type': 'binlog'},
            ['source.path is required', 'source.format is required', 'source.pk is required'],
        ),
        ({'source.type': 'redis'}, ['source.uri is required']),
        ({'source.type': 'file', 'source.path': '/data/orders.csv'}, ['source.format is required']),
        (
            {'source.type': 'ftp', 'source.uri': 'ftp://example.com/orders.csv'},
            ['source.format is required'],
        ),
        (
            {'source.type': 'sftp', 'source.uri': 'sftp://example.com/orders.csv'},
            ['source.format is required'],
        ),
        ({'source.type': 's3'}, ['source.uri is required']),
        ({'source.type': 'api'}, ['source.url is required']),
        ({'sink.type': 'file'}, ['sink.path is required', 'sink.format is required']),
        ({'sink.type': 's3'}, ['sink.uri is required', 'sink.format is required']),
        ({'sink.type': 'duckdb'}, ['sink.table is required']),
        ({'sink.type': 'rdbms'}, ['sink.table is required']),
    ]
    for payload, expected in error_cases:
        _assert_step_metadata_messages(payload, expected)

    ok_cases = [
        {
            'source.type': 'rdbms',
            RESOURCE_URI: SQL_RESOURCE_URI,
            SQL_DIALECT: 'postgres',
        },
        {'source.type': 'duckdb', 'source.table': 'orders'},
        {
            'source.type': 'dolphindb',
            RESOURCE_URI: DDB_RESOURCE_URI,
            DDB_TARGET_TABLE: 'orders',
        },
        {
            'source.type': 'file',
            'source.path': '/data/orders.csv',
            'source.format': 'parquet',
        },
        {
            'source.type': 'ftp',
            'source.uri': 'ftp://example.com/orders.csv',
            'source.format': 'csv',
        },
        {
            'source.type': 'sftp',
            'source.uri': 'sftp://example.com/orders.csv',
            'source.format': 'csv',
        },
        {
            'source.type': 's3',
            'source.uri': 's3://bucket/orders',
            'source.format': 'parquet',
        },
        {'source.type': 'api', 'source.url': 'https://api.example.com/orders'},
        {
            'sink.type': 'file',
            'sink.path': '/data/out.csv',
            'sink.format': 'csv',
        },
        {
            'sink.type': 's3',
            'sink.uri': 's3://bucket/out',
            'sink.format': 'parquet',
        },
        {'sink.type': 'duckdb', 'sink.table': 'orders'},
    ]
    for payload in ok_cases:
        _assert_step_metadata_ok(payload)


def test_validate_step_semantics_kafka_requires_params() -> None:
    issues = validate_metadata(
        {'source.type': 'kafka'},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('source.params or source.uri is required' in issue.message for issue in issues)

    ok = validate_metadata(
        {'source.type': 'kafka', 'source.params': {'topics': ['orders']}},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert ok == []


def test_validate_step_semantics_accepts_registered_binlog_mysql_keys() -> None:
    _assert_step_metadata_ok(
        {
            'source.type': 'binlog',
            'source.path': '/data/mysql/binlog.jsonl',
            'source.format': 'binlog-jsonl',
            'source.pk': {'daily_bars': 'bar_id'},
            'source.mysql.database': 'market_ods',
            'source.mysql.table': 'daily_bars',
            'source.mysql.server_id': 11,
        }
    )


def test_validate_step_semantics_memmap_requirements() -> None:
    issues = validate_metadata(
        {
            'source.type': 'memmap',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    messages = [issue.message for issue in issues]
    assert any('source.path is required' in msg for msg in messages)
    assert any('memmap.dtype is required' in msg for msg in messages)
    assert any('memmap.shape is required' in msg for msg in messages)

    issues = validate_metadata(
        {
            'sink.type': 'memmap',
            'memmap.dtype': 'float32',
            'memmap.shape': '2,2',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('sink.path is required when sink.type=memmap' in issue.message for issue in issues)

    issues = validate_metadata(
        {
            'sink.type': 'memmap',
            'sink.path': '/data/out.dat',
            'memmap.dtype': 'float32',
            'memmap.shape': '2,2',
            'memmap.mode': 'bad',
            'memmap.order': 'Q',
            'memmap.offset': -1,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    messages = [issue.message for issue in issues]
    assert any('memmap.mode must be one of' in msg for msg in messages)
    assert any('memmap.order must be one of' in msg for msg in messages)
    assert any('memmap.offset must be a non-negative integer' in msg for msg in messages)


def test_validate_step_semantics_memmap_layout_and_shard_rows() -> None:
    issues = validate_metadata(
        {
            'source.type': 'memmap',
            'source.path': '/data/in.dat',
            'memmap.dtype': 'float32',
            'memmap.shape': '2,2',
            'memmap.layout': 'bad',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('memmap.layout must be one of' in issue.message for issue in issues)

    issues = validate_metadata(
        {
            'source.type': 'memmap',
            'source.path': '/data/in.dat',
            'memmap.dtype': 'float32',
            'memmap.shape': '2,2',
            'memmap.shard.rows': 0,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('memmap.shard.rows must be a positive integer' in issue.message for issue in issues)


def test_validate_checkpoint_semantics_requires_uri_and_type() -> None:
    issues = validate_metadata(
        {
            'checkpoint.store.type': 'file',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('checkpoint.store.uri is required' in issue.message for issue in issues)

    issues = validate_metadata(
        {
            'checkpoint.store.uri': '/tmp/checkpoint.json',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('checkpoint.store.type is required' in issue.message for issue in issues)

    issues = validate_metadata(
        {
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': '/tmp/checkpoint.json',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert issues == []


def test_validate_step_semantics_dolphindb_sink_requires_table() -> None:
    issues = validate_metadata(
        {
            'sink.type': 'dolphindb',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('sink.table is required' in issue.message for issue in issues)
