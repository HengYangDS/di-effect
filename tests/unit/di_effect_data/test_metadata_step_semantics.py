"""Step-level metadata semantics tests."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_validation import validate_metadata

SQL_RESOURCE_URI = 'res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1'
DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Helpers
# ============================================================================


def _validate_step_metadata(payload: Dict[str, object]) -> List[ValidationIssue]:
    """Validate step metadata."""
    return validate_metadata(
        payload,
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )


def _assert_step_metadata_messages(payload: Dict[str, object], expected: List[str]) -> None:
    """Return assert step metadata messages."""
    messages = [issue.message for issue in _validate_step_metadata(payload)]
    for msg in expected:
        assert any(msg in text for text in messages)


def _assert_step_metadata_ok(payload: Dict[str, object]) -> None:
    """Return assert step metadata ok."""
    assert _validate_step_metadata(payload) == []


# ============================================================================
# Tests
# ============================================================================


def test_validate_step_semantics_sql_ddb_cache_obs():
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
    assert any('{0} requires {1}'.format(SQL_MODE, RESOURCE_URI) in msg for msg in messages)
    assert any(
        '{0} is required when {1} is set'.format(RESOURCE_URI, DDB_TARGET_TABLE) in msg
        for msg in messages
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
    assert any('{0} is required for SQL steps'.format(RESOURCE_URI) in msg for msg in messages)
    assert any(
        '{0} is required when {1} is set'.format(RESOURCE_URI, DDB_TARGET_TABLE) in msg
        for msg in messages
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
        '{0} is required when {1} is set'.format(DDB_TARGET_TABLE, RESOURCE_URI) in issue.message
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
    assert any('{0} must be a res:// URI'.format(RESOURCE_URI) in issue.message for issue in issues)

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
    assert any(
        '{0} requires {1}'.format(SQL_MODE, RESOURCE_URI) in issue.message for issue in issues
    )


def test_validate_step_semantics_source_and_sink_requirements():
    error_cases = [
        (
            {'source.path': '/data/orders.csv', 'sink.path': '/data/out.csv'},
            ['source.type is required', 'sink.type is required'],
        ),
        ({'source.type': 'rdbms'}, ['source.table or {0} is required'.format(RESOURCE_URI)]),
        ({'source.type': 'duckdb'}, ['source.table or {0} is required'.format(RESOURCE_URI)]),
        ({'source.type': 'dolphindb'}, ['{0} is required'.format(RESOURCE_URI)]),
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


def test_validate_step_semantics_memmap_requirements():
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


def test_validate_step_semantics_memmap_layout_and_shard_rows():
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


def test_validate_step_semantics_dolphindb_sink_requires_table():
    issues = validate_metadata(
        {
            'sink.type': 'dolphindb',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('sink.table is required' in issue.message for issue in issues)
