"""Step-level metadata policy semantics.

Responsibility: Validate step metadata to prevent inconsistent IO/runtime policy states.
Usage: Call during policy evaluation to surface step-level semantic issues.
Boundary: Does not execute step logic or perform runtime IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

from di_effect_core.diagnostics.validation import issue
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_policy._shared import _as_int_value
from di_effect_data.metadata_policy._shared import _require_any_when
from di_effect_data.metadata_policy._shared import _require_positive_int
from di_effect_data.metadata_policy._shared import _require_when
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_step_semantics',
]

# ============================================================================
# Public API
# ============================================================================


def validate_step_semantics(metadata: Mapping[str, object], strict: bool) -> list:
    """Validate step metadata semantics.

    Args:
        metadata (Mapping[str, object]): Step metadata to validate.
        strict (bool): Whether to enforce strict validation rules.

    Returns:
        list: A list of validation issues for policy evaluation.
    """
    issues = []
    resource_uri = metadata.get(RESOURCE_URI)
    if (
        strict
        and resource_uri is not None
        and (not isinstance(resource_uri, str) or not is_resource_uri(resource_uri))
    ):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} must be a res:// URI'.format(RESOURCE_URI),
                key=RESOURCE_URI,
            )
        )
    issues.extend(_validate_sql_semantics(metadata))
    issues.extend(_validate_ddb_semantics(metadata))
    issues.extend(_validate_source_semantics(metadata))
    issues.extend(_validate_sink_semantics(metadata))
    issues.extend(_validate_checkpoint_semantics(metadata))
    issues.extend(_validate_cache_semantics(metadata))
    issues.extend(_validate_observability_semantics(metadata))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _infer_resource_type(value: object) -> object:
    """Infer resource type from a resource URI.

    Args:
        value (object): Value that may be a resource URI.

    Returns:
        object: Parsed resource type or None when unavailable.
    """
    if isinstance(value, str) and is_resource_uri(value):
        try:
            return parse_resource_uri(value).type
        except ValueError:
            return None
    return None


def _validate_sql_semantics(metadata: Mapping[str, object]) -> list:
    """Validate sql semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    sql_dialect = metadata.get(SQL_DIALECT)
    sql_mode = metadata.get(SQL_MODE)
    resource_uri = metadata.get(RESOURCE_URI)
    resource_type = metadata.get(RESOURCE_TYPE)
    inferred_type = _infer_resource_type(resource_uri)
    uses_sql = (
        sql_dialect is not None
        or sql_mode is not None
        or resource_type == 'sql'
        or inferred_type == 'sql'
    )
    _require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=uses_sql,
        message='{0} is required for SQL steps'.format(RESOURCE_URI),
    )
    if uses_sql and resource_type is not None and str(resource_type) != 'sql':
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} must be sql for SQL steps'.format(RESOURCE_TYPE),
                key=RESOURCE_TYPE,
            )
        )
    _require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=bool(sql_mode),
        message='{0} requires {1}'.format(SQL_MODE, RESOURCE_URI),
    )
    return issues


def _validate_ddb_semantics(metadata: Mapping[str, object]) -> list:
    """Validate ddb semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    resource_uri = metadata.get(RESOURCE_URI)
    ddb_target = metadata.get(DDB_TARGET_TABLE)
    resource_type = metadata.get(RESOURCE_TYPE)
    inferred_type = _infer_resource_type(resource_uri)
    uses_ddb = ddb_target is not None or resource_type == 'ddb' or inferred_type == 'ddb'
    requires_target = resource_uri and (
        resource_type == 'ddb' or inferred_type == 'ddb' or ddb_target is not None
    )
    _require_when(
        metadata,
        issues,
        key=DDB_TARGET_TABLE,
        condition=bool(requires_target),
        message='{0} is required when {1} is set'.format(DDB_TARGET_TABLE, RESOURCE_URI),
    )
    _require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=ddb_target is not None,
        message='{0} is required when {1} is set'.format(RESOURCE_URI, DDB_TARGET_TABLE),
    )
    _require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=uses_ddb and ddb_target is None,
        message='{0} is required for dolphindb steps'.format(RESOURCE_URI),
    )
    if uses_ddb and resource_type is not None and str(resource_type) != 'ddb':
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} must be ddb for dolphindb steps'.format(RESOURCE_TYPE),
                key=RESOURCE_TYPE,
            )
        )
    return issues


def _validate_source_semantics(metadata: Mapping[str, object]) -> list:
    """Validate source semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    source_keys = [key for key in metadata if isinstance(key, str) and key.startswith('source.')]
    source_type = metadata.get('source.type')
    if source_keys and not source_type:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.type is required when source metadata is set',
                key='source.type',
            )
        )
    _require_any_when(
        metadata,
        issues,
        keys=('source.table', RESOURCE_URI),
        condition=source_type == 'rdbms',
        message='source.table or {0} is required when source.type=rdbms'.format(RESOURCE_URI),
        issue_key='source.table',
    )
    _require_any_when(
        metadata,
        issues,
        keys=('source.table', RESOURCE_URI),
        condition=source_type == 'duckdb',
        message='source.table or {0} is required when source.type=duckdb'.format(RESOURCE_URI),
        issue_key='source.table',
    )
    source_required = (
        ('file', ('source.path', 'source.format')),
        ('binlog', ('source.path', 'source.pk', 'source.format')),
        ('memmap', ('source.path',)),
        ('ftp', ('source.uri', 'source.format')),
        ('s3', ('source.uri', 'source.format')),
        ('oss', ('source.uri', 'source.format')),
    )
    for expected_type, keys in source_required:
        for key in keys:
            _require_when(
                metadata,
                issues,
                key=key,
                condition=source_type == expected_type,
                message='{0} is required when source.type={1}'.format(key, expected_type),
            )
    _require_any_when(
        metadata,
        issues,
        keys=('source.uri', 'source.url'),
        condition=source_type == 'redis',
        message='source.uri is required when source.type=redis',
        issue_key='source.uri',
    )
    _require_any_when(
        metadata,
        issues,
        keys=('source.uri', 'source.params'),
        condition=source_type == 'kafka',
        message='source.params or source.uri is required when source.type=kafka',
        issue_key='source.params',
    )
    _require_when(
        metadata,
        issues,
        key='source.url',
        condition=source_type == 'api',
        message='source.url is required when source.type=api',
    )
    _require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=source_type == 'dolphindb',
        message='{0} is required when source.type=dolphindb'.format(RESOURCE_URI),
    )
    if source_type == 'memmap':
        issues.extend(_validate_memmap_semantics(metadata))
    return issues


def _validate_sink_semantics(metadata: Mapping[str, object]) -> list:
    """Validate sink semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    sink_keys = [key for key in metadata if isinstance(key, str) and key.startswith('sink.')]
    sink_type = metadata.get('sink.type')
    if sink_keys and not sink_type:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='sink.type is required when sink metadata is set',
                key='sink.type',
            )
        )
    sink_required = (
        ('file', ('sink.path', 'sink.format')),
        ('s3', ('sink.uri', 'sink.format')),
        ('oss', ('sink.uri', 'sink.format')),
        ('ftp', ('sink.uri', 'sink.format')),
        ('duckdb', ('sink.table',)),
        ('dolphindb', ('sink.table',)),
        ('rdbms', ('sink.table',)),
        ('memmap', ('sink.path',)),
    )
    for expected_type, keys in sink_required:
        for key in keys:
            _require_when(
                metadata,
                issues,
                key=key,
                condition=sink_type == expected_type,
                message='{0} is required when sink.type={1}'.format(key, expected_type),
            )
    if sink_type == 'memmap':
        issues.extend(_validate_memmap_semantics(metadata))
    return issues


def _validate_memmap_semantics(metadata: Mapping[str, object]) -> list:
    """Validate memmap semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    dtype = metadata.get('memmap.dtype')
    shape = metadata.get('memmap.shape')
    if not dtype:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.dtype is required for memmap',
                key='memmap.dtype',
            )
        )
    if not shape:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.shape is required for memmap',
                key='memmap.shape',
            )
        )
    mode = metadata.get('memmap.mode')
    if mode is not None and mode not in ('r', 'r+', 'w+', 'c'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.mode must be one of r, r+, w+, c',
                key='memmap.mode',
            )
        )
    order = metadata.get('memmap.order')
    if order is not None and order not in ('C', 'F'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.order must be one of C, F',
                key='memmap.order',
            )
        )
    offset = metadata.get('memmap.offset')
    if offset is not None:
        int_offset = _as_int_value(offset)
        if int_offset is None or int_offset < 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='memmap.offset must be a non-negative integer',
                    key='memmap.offset',
                )
            )
    layout = metadata.get('memmap.layout')
    if layout is not None and (not isinstance(layout, str) or layout not in ('file', 'dir')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.layout must be one of file, dir',
                key='memmap.layout',
            )
        )
    _require_positive_int(
        metadata,
        issues,
        key='memmap.shard.rows',
        message='memmap.shard.rows must be a positive integer',
    )
    return issues


def _validate_checkpoint_semantics(metadata: Mapping[str, object]) -> list:
    """Validate checkpoint semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    store_type = metadata.get('checkpoint.store.type')
    store_uri = metadata.get('checkpoint.store.uri')
    if store_type and not store_uri:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='checkpoint.store.uri is required when checkpoint.store.type is set',
                key='checkpoint.store.uri',
            )
        )
    if store_uri and not store_type:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='checkpoint.store.type is required when checkpoint.store.uri is set',
                key='checkpoint.store.type',
            )
        )
    return issues


def _validate_cache_semantics(metadata: Mapping[str, object]) -> list:
    """Validate cache semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    _require_positive_int(
        metadata,
        issues,
        key='cache.ttl_s',
        message='cache.ttl_s must be positive',
    )
    return issues


def _validate_observability_semantics(metadata: Mapping[str, object]) -> list:
    """Validate observability semantics.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        list: Computed result.
    """
    issues = []
    if 'obs.volume.min' in metadata and 'obs.volume.max' in metadata:
        min_val = metadata.get('obs.volume.min')
        max_val = metadata.get('obs.volume.max')
        min_int = _as_int_value(min_val)
        max_int = _as_int_value(max_val)
        if min_int is not None and max_int is not None and min_int > max_int:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='obs.volume.min cannot exceed obs.volume.max',
                    key='obs.volume.min',
                )
            )
    return issues
