"""Tests for orchestration metadata helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

import pytest

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_data import metadata_keys
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.metadata_policy.core import validate_policy_semantics
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.defaults import ALLOW_ALL_METADATA_REGISTRY
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.loader import load_policy_registry
from di_effect_data.metadata_registry.merge import merge_metadata
from di_effect_data.metadata_registry.models import RegistryKey
from di_effect_data.metadata_registry.models import RegistryProfile
from di_effect_data.metadata_registry.parsing import is_valid_metadata_key
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.metadata_validation import _validate_value_type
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


def test_is_valid_metadata_key():
    assert not is_valid_metadata_key('')
    assert not is_valid_metadata_key(None)  # type: ignore[arg-type]
    assert is_valid_metadata_key('policy.retry')
    assert is_valid_metadata_key('quality.sla.max')
    assert not is_valid_metadata_key('Policy.retry')
    assert not is_valid_metadata_key('policy')
    assert not is_valid_metadata_key('policy..retry')
    assert not is_valid_metadata_key('.policy.retry')
    assert not is_valid_metadata_key('policy.retry.')


def test_validation_issue_to_dict():
    issue = ValidationIssue(level='error', message='bad', key='x')
    assert issue.to_dict() == {
        'message': 'bad',
        'code': None,
        'path': [],
        'meta': {},
        'level': 'error',
        'key': 'x',
    }


def test_default_registry_contains_profiles_and_keys():
    registry = DEFAULT_METADATA_REGISTRY
    assert registry.get_key('audit.sink') is not None
    assert registry.get_key('bi.model') is not None
    assert registry.get_key('bi.metrics') is not None
    assert registry.get_key('bi.workspace') is not None
    governance = registry.get_profile('governance')
    assert governance is not None
    assert 'audit.sink' in governance.required
    assert 'ownership.team' in governance.required


def test_validate_metadata_reports_invalid_keys():
    issues = validate_metadata(
        {1: 'x', 'Policy.retry': 1}, registry=None, strict=True, scope='pipeline'
    )
    messages = [issue.message for issue in issues]
    assert any('metadata key must be a string' in msg for msg in messages)
    assert any('metadata key must be lower-case' in msg for msg in messages)
    assert any(issue.level == LEVEL_ERROR for issue in issues)


def test_validate_metadata_unknown_keys_warning():
    issues = validate_metadata(
        {'custom.flag': True}, registry=DEFAULT_METADATA_REGISTRY, strict=False, scope='pipeline'
    )
    warnings = [issue for issue in issues if issue.level == 'warning']
    assert len(warnings) == 1
    assert warnings[0].key == 'custom.flag'


def test_validate_metadata_unknown_keys_strict():
    issues = validate_metadata(
        {'custom.flag': True}, registry=DEFAULT_METADATA_REGISTRY, strict=True, scope='pipeline'
    )
    assert any(issue.level == 'error' for issue in issues)


def test_validate_metadata_type_mismatch():
    issues = validate_metadata(
        {'audit.sink': 123}, registry=DEFAULT_METADATA_REGISTRY, strict=True, scope='pipeline'
    )
    assert any('must be a string' in issue.message for issue in issues)


def test_validate_metadata_scope_mismatch():
    issues = validate_metadata(
        {'audit.sink': 'sink'}, registry=DEFAULT_METADATA_REGISTRY, strict=True, scope='step'
    )
    assert any('scope' in issue.message for issue in issues)


def test_validate_metadata_profile_required_keys():
    issues = validate_metadata(
        {'audit.sink': 'sink'},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
        profile='governance',
    )
    assert any('missing required metadata key' in issue.message for issue in issues)


def test_allow_all_registry_accepts_unknown_key():
    issues = validate_metadata(
        {'custom.flag': True},
        registry=ALLOW_ALL_METADATA_REGISTRY,
        strict=False,
        scope='pipeline',
    )
    assert issues == []


def test_merge_metadata_precedence():
    defaults = {'cache.ttl_s': 10, 'quality.checks': ['row_count']}
    pipeline_meta = {'quality.checks': ['schema'], 'catalog.name': 'orders'}
    step_meta = {'cache.ttl_s': 30}
    merged = merge_metadata(pipeline_meta, step_meta, defaults=defaults)
    assert merged['cache.ttl_s'] == 30
    assert merged['quality.checks'] == ['schema']
    assert merged['catalog.name'] == 'orders'


def test_merge_metadata_handles_none_inputs():
    merged = merge_metadata(None, None, defaults={'cache.ttl_s': 10})
    assert merged['cache.ttl_s'] == 10
    merged_no_defaults = merge_metadata({'cache.ttl_s': 20}, None)
    assert merged_no_defaults['cache.ttl_s'] == 20


def test_load_policy_registry_from_path():
    repo_root = Path(__file__).resolve()
    while repo_root != repo_root.parent:
        if (repo_root / 'pyproject.toml').exists():
            break
        repo_root = repo_root.parent
    registry_path = (
        repo_root
        / 'packages'
        / 'di-effect-data'
        / 'src'
        / 'di_effect_data'
        / 'policy'
        / 'registry.toml'
    )
    registry = load_policy_registry(str(registry_path))
    assert registry.version
    assert registry.get_key('audit.sink') is not None


def test_metadata_keys_align_with_registry():
    registry = DEFAULT_METADATA_REGISTRY
    missing = []
    for name in metadata_keys.__all__:
        key = getattr(metadata_keys, name)
        if registry.get_key(key) is None:
            missing.append('{0}={1}'.format(name, key))
    assert missing == []


def test_registry_validate_method():
    issues = DEFAULT_METADATA_REGISTRY.validate(
        {'audit.sink': 'openlineage'},
        strict=True,
        scope='pipeline',
        profile='base',
    )
    assert issues == []


def test_registry_from_mapping_rejects_invalid_shape():
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping('bad')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping({'version': 1, 'profiles': {}, 'keys': []})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({'version': '1.0', 'profiles': [], 'keys': []})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping(
            {'version': '1.0', 'profiles': {'bad': {'required': 'x'}}, 'keys': []}
        )
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({'version': '1.0', 'profiles': {}, 'keys': {}})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({'version': '1.0', 'profiles': {}, 'keys': ['bad']})
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping({'version': '1.0', 'profiles': {1: {}}, 'keys': []})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({'version': '1.0', 'profiles': {'bad': 'x'}, 'keys': []})
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(
            {'version': '1.0', 'profiles': {'bad': {'required': [1]}}, 'keys': []}
        )


def test_registry_from_mapping_rejects_invalid_keys():
    base = {
        'version': '1.0',
        'profiles': {'base': {'required': []}},
        'keys': [
            {
                'key': 'valid.key',
                'scope': 'pipeline',
                'type': 'str',
                'purpose': 'x',
                'example': 'y',
            }
        ],
    }

    invalid_key = dict(base)
    invalid_key['keys'] = [
        {
            'key': 'bad',
            'scope': 'pipeline',
            'type': 'str',
            'purpose': 'x',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(invalid_key)

    duplicate_key = dict(base)
    duplicate_key['keys'] = list(base['keys']) + list(base['keys'])
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(duplicate_key)

    invalid_scope = dict(base)
    invalid_scope['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'bad',
            'type': 'str',
            'purpose': 'x',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(invalid_scope)

    invalid_type = dict(base)
    invalid_type['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'type': 'bad',
            'purpose': 'x',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(invalid_type)

    bad_enum = dict(base)
    bad_enum['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'type': 'enum',
            'purpose': 'x',
            'example': 'y',
            'enum': [],
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(bad_enum)

    enum_values = dict(base)
    enum_values['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'type': 'enum',
            'purpose': 'x',
            'example': 'y',
            'enum': [1],
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(enum_values)

    enum_on_non_enum = dict(base)
    enum_on_non_enum['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'type': 'str',
            'purpose': 'x',
            'example': 'y',
            'enum': ['x'],
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(enum_on_non_enum)

    profile_missing_key = dict(base)
    profile_missing_key['profiles'] = {'governance': {'required': ['missing.key']}}
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(profile_missing_key)

    missing_key = dict(base)
    missing_key['keys'] = [
        {
            'scope': 'pipeline',
            'type': 'str',
            'purpose': 'x',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_key)

    missing_purpose = dict(base)
    missing_purpose['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'type': 'str',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_purpose)

    missing_scope = dict(base)
    missing_scope['keys'] = [
        {
            'key': 'valid.key',
            'type': 'str',
            'purpose': 'x',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_scope)

    missing_type = dict(base)
    missing_type['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'purpose': 'x',
            'example': 'y',
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_type)

    enum_not_list = dict(base)
    enum_not_list['keys'] = [
        {
            'key': 'valid.key',
            'scope': 'pipeline',
            'type': 'enum',
            'purpose': 'x',
            'example': 'y',
            'enum': 'bad',
        }
    ]
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping(enum_not_list)


def test_validate_metadata_invalid_scope_returns_error():
    issues = validate_metadata(
        {'audit.sink': 'sink'}, registry=DEFAULT_METADATA_REGISTRY, strict=True, scope='bad'
    )
    assert any('scope' in issue.message for issue in issues)


def test_validate_metadata_type_errors_pipeline():
    issues = validate_metadata(
        {
            'audit.sink': 1,
            'lineage.emit': 'yes',
            'obs.freshness_sla_s': True,
            'partition.granularity': 'year',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    messages = [issue.message for issue in issues]
    assert any("audit.sink' must be a string" in msg for msg in messages)
    assert any("lineage.emit' must be a boolean" in msg for msg in messages)
    assert any("obs.freshness_sla_s' must be an integer" in msg for msg in messages)
    assert any("partition.granularity' must be one of" in msg for msg in messages)


def test_validate_metadata_type_errors_step():
    issues = validate_metadata(
        {
            'cache.enabled': 'yes',
            'cache.ttl_s': True,
            'resource.cpu': 'high',
            SQL_PARAMS: ['x'],
            'quality.checks': ['ok', 1],
            'obs.drift.threshold': 'bad',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    messages = [issue.message for issue in issues]
    assert any("cache.enabled' must be a boolean" in msg for msg in messages)
    assert any("cache.ttl_s' must be an integer" in msg for msg in messages)
    assert any("resource.cpu' must be a number" in msg for msg in messages)
    assert any("'{0}' must be a mapping".format(SQL_PARAMS) in msg for msg in messages)
    assert any("quality.checks' must be a list of strings" in msg for msg in messages)
    assert any("obs.drift.threshold' must be a number" in msg for msg in messages)


def test_validate_metadata_valid_types():
    issues = validate_metadata(
        {
            'audit.sink': 'openlineage',
            'lineage.emit': True,
            'obs.freshness_sla_s': 120,
            'partition.granularity': 'day',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    assert issues == []

    issues = validate_metadata(
        {
            'cache.enabled': True,
            'cache.ttl_s': 10,
            'resource.cpu': 1.5,
            SQL_PARAMS: {'ds': '2024-01-01'},
            'quality.checks': ['row_count'],
            'obs.drift.threshold': 0.2,
            'obs.volume.min': 10,
            'obs.volume.max': 20,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert issues == []

    issues = validate_metadata(
        {'trigger.type': 1},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    assert any('must be a string' in issue.message for issue in issues)

    issues = validate_metadata(
        {'quality.checks': 'row_count'},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='step',
    )
    assert any('must be a list of strings' in issue.message for issue in issues)


def test_validate_metadata_profile_unknown_profile():
    issues = validate_metadata(
        {'audit.sink': 'sink'},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
        profile='missing',
    )
    assert any('validation profile' in issue.message for issue in issues)


def test_validate_required_keys_scope_mismatch_and_missing_key():
    registry_missing = MetadataRegistry(
        version='1.0',
        keys={},
        profiles={'test': RegistryProfile(name='test', required=('missing.key',))},
    )
    issues = validate_metadata(
        {'audit.sink': 'openlineage'},
        registry=registry_missing,
        strict=True,
        scope='pipeline',
        profile='test',
    )
    assert all('missing required metadata key' not in issue.message for issue in issues)

    audit_key = DEFAULT_METADATA_REGISTRY.get_key('audit.sink')
    registry_mismatch = MetadataRegistry(
        version='1.0',
        keys={'audit.sink': audit_key},
        profiles={'test': RegistryProfile(name='test', required=('audit.sink',))},
    )
    issues = validate_metadata(
        {'audit.sink': 'openlineage'},
        registry=registry_mismatch,
        strict=True,
        scope='step',
        profile='test',
    )
    assert any('scope' in issue.message for issue in issues)
    assert all('missing required metadata key' not in issue.message for issue in issues)


def test_validate_pipeline_semantics_trigger_and_backfill():
    issues = validate_metadata(
        {
            'trigger.type': 'event',
            'backfill.max_runs': 0,
            'backfill.dedup_key': 'event_id',
            'lifecycle.retention_days': 0,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    messages = [issue.message for issue in issues]
    assert any('trigger.source is required' in msg for msg in messages)
    assert any('trigger.event is required' in msg for msg in messages)
    assert any('backfill.window or backfill.event_window' in msg for msg in messages)
    assert any('backfill.dedup_key requires backfill.event_window' in msg for msg in messages)
    assert any('backfill.max_runs must be positive' in msg for msg in messages)
    assert any('lifecycle.retention_days must be positive' in msg for msg in messages)

    issues = validate_metadata(
        {
            'trigger.type': 'schedule',
            'trigger.event': 'orders',
            'backfill.event_window': 'PT6H',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    messages = [issue.message for issue in issues]
    assert any('trigger.event requires trigger.type=event' in msg for msg in messages)
    assert any('backfill.event_window requires trigger.type=event' in msg for msg in messages)


def test_validate_step_semantics_kafka_requires_params():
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

    issues = validate_metadata(
        {
            'trigger.type': 'event',
            'trigger.source': 'dataset',
            'trigger.event': 'orders',
            'backfill.window': '2024-01-01/2024-01-02',
            'backfill.max_runs': 1,
            'lifecycle.retention_days': 7,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    assert issues == []

    issues = validate_metadata(
        {
            'trigger.type': 'event',
            'trigger.source': 'dataset',
            'trigger.event': 'orders',
            'backfill.window': '2024-01-01/2024-01-02',
            'backfill.event_window': 'PT6H',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=False,
        scope='pipeline',
    )
    assert any('overrides backfill.window' in issue.message for issue in issues)
    assert any(issue.level == 'warning' for issue in issues)

    issues = validate_metadata(
        {
            'trigger.type': 'event',
            'trigger.source': 'dataset',
            'trigger.event': 'orders',
            'backfill.window': '2024-01-01/2024-01-02',
            'backfill.event_window': 'PT6H',
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    assert any('overrides backfill.window' in issue.message for issue in issues)
    assert any(issue.level == LEVEL_ERROR for issue in issues)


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
    assert any(
        '{0} must be a res:// or resource:// URI'.format(RESOURCE_URI) in issue.message
        for issue in issues
    )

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


def test_validate_policy_semantics_empty_metadata():
    issues = validate_policy_semantics({}, scope='pipeline')
    assert issues == []


def test_validate_checkpoint_semantics_requires_uri_and_type():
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


def test_validate_value_type_unsupported():
    bad_key = RegistryKey(
        key='custom.key',
        scope='pipeline',
        type='custom',
        purpose='x',
        example='y',
    )
    message = _validate_value_type('custom.key', 'value', bad_key)
    assert 'unsupported type' in message
