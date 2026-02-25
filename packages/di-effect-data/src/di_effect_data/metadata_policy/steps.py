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
from di_effect_data.metadata_keys import DDB_SCRIPT_PATH
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PATH
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_stdlib.resources import is_resource_uri
from di_effect_stdlib.resources import parse_resource_uri

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_step_semantics',
]

# ============================================================================
# Public API
# ============================================================================


def validate_step_semantics(metadata: Mapping[str, object], _strict: bool) -> list:
    """Validate step metadata semantics.

    Args:
        metadata: Step metadata to validate.
        _strict: Reserved for compatibility with strict evaluation flows.

    Returns:
        A list of validation issues for policy evaluation.
    """
    issues = []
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


def _validate_sql_semantics(metadata: Mapping[str, object]) -> list:
    """Validate sql semantics."""
    issues = []
    sql_path = metadata.get(SQL_PATH)
    sql_dialect = metadata.get(SQL_DIALECT)
    sql_mode = metadata.get(SQL_MODE)
    resource_uri = metadata.get(RESOURCE_URI)
    resource_type = metadata.get(RESOURCE_TYPE)
    inferred_type = None
    if isinstance(resource_uri, str) and is_resource_uri(resource_uri):
        try:
            inferred_type = parse_resource_uri(resource_uri).type
        except ValueError:
            inferred_type = None
    uses_sql = (
        sql_path is not None
        or sql_dialect is not None
        or sql_mode is not None
        or resource_type == 'sql'
        or inferred_type == 'sql'
    )
    if sql_path is not None:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is deprecated; use {1}'.format(SQL_PATH, RESOURCE_URI),
                key=SQL_PATH,
            )
        )
    if uses_sql and not resource_uri:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is required for SQL steps'.format(RESOURCE_URI),
                key=RESOURCE_URI,
            )
        )
    if uses_sql and resource_type is not None and str(resource_type) != 'sql':
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} must be sql for SQL steps'.format(RESOURCE_TYPE),
                key=RESOURCE_TYPE,
            )
        )
    if sql_mode and not resource_uri:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} requires {1}'.format(SQL_MODE, RESOURCE_URI),
                key=SQL_MODE,
            )
        )
    return issues


def _validate_ddb_semantics(metadata: Mapping[str, object]) -> list:
    """Validate ddb semantics."""
    issues = []
    legacy_ddb_script = metadata.get(DDB_SCRIPT_PATH)
    resource_uri = metadata.get(RESOURCE_URI)
    ddb_target = metadata.get(DDB_TARGET_TABLE)
    resource_type = metadata.get(RESOURCE_TYPE)
    inferred_type = None
    if isinstance(resource_uri, str) and is_resource_uri(resource_uri):
        try:
            inferred_type = parse_resource_uri(resource_uri).type
        except ValueError:
            inferred_type = None
    ddb_script = legacy_ddb_script
    if (
        ddb_script is None
        and resource_uri
        and (resource_type == 'ddb' or inferred_type == 'ddb' or ddb_target is not None)
    ):
        ddb_script = resource_uri
    uses_ddb = (
        ddb_target is not None
        or ddb_script is not None
        or resource_type == 'ddb'
        or inferred_type == 'ddb'
    )
    if legacy_ddb_script is not None:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is deprecated; use {1}'.format(DDB_SCRIPT_PATH, RESOURCE_URI),
                key=DDB_SCRIPT_PATH,
            )
        )
    if ddb_script and not ddb_target:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is required when {1} is set'.format(
                    DDB_TARGET_TABLE,
                    RESOURCE_URI,
                ),
                key=DDB_TARGET_TABLE,
            )
        )
    if ddb_target and not ddb_script:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is required when {1} is set'.format(
                    RESOURCE_URI,
                    DDB_TARGET_TABLE,
                ),
                key=RESOURCE_URI,
            )
        )
    if uses_ddb and not ddb_script and ddb_target is None:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is required for dolphindb steps'.format(RESOURCE_URI),
                key=RESOURCE_URI,
            )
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


def _validate_source_semantics(metadata: Mapping[str, object]) -> list:  # noqa: C901
    """Validate source semantics."""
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
    if source_type == 'rdbms' and not (metadata.get(RESOURCE_URI) or metadata.get('source.table')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.table or {0} is required when source.type=rdbms'.format(
                    RESOURCE_URI
                ),
                key='source.table',
            )
        )
    if source_type == 'duckdb' and not (metadata.get(RESOURCE_URI) or metadata.get('source.table')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.table or {0} is required when source.type=duckdb'.format(
                    RESOURCE_URI
                ),
                key='source.table',
            )
        )
    if source_type == 'file' and not metadata.get('source.path'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.path is required when source.type=file',
                key='source.path',
            )
        )
    if source_type == 'binlog' and not metadata.get('source.path'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.path is required when source.type=binlog',
                key='source.path',
            )
        )
    if source_type == 'binlog' and not metadata.get('source.pk'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.pk is required when source.type=binlog',
                key='source.pk',
            )
        )
    if source_type == 'memmap' and not metadata.get('source.path'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.path is required when source.type=memmap',
                key='source.path',
            )
        )
    if source_type in ('ftp', 's3', 'oss') and not metadata.get('source.uri'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.uri is required when source.type={0}'.format(source_type),
                key='source.uri',
            )
        )
    if source_type in ('file', 'ftp', 's3', 'oss', 'binlog') and not metadata.get('source.format'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.format is required when source.type={0}'.format(source_type),
                key='source.format',
            )
        )
    if source_type == 'redis' and not (metadata.get('source.uri') or metadata.get('source.url')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.uri is required when source.type=redis',
                key='source.uri',
            )
        )
    if source_type == 'kafka' and not (metadata.get('source.uri') or metadata.get('source.params')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.params or source.uri is required when source.type=kafka',
                key='source.params',
            )
        )
    if source_type == 'api' and not metadata.get('source.url'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.url is required when source.type=api',
                key='source.url',
            )
        )
    if source_type == 'dolphindb' and not metadata.get(RESOURCE_URI):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='{0} is required when source.type=dolphindb'.format(RESOURCE_URI),
                key=RESOURCE_URI,
            )
        )
    if source_type == 'memmap':
        issues.extend(_validate_memmap_semantics(metadata))
    return issues


def _validate_sink_semantics(metadata: Mapping[str, object]) -> list:  # noqa: C901
    """Validate sink semantics."""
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
    if sink_type == 'file':
        if not metadata.get('sink.path'):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='sink.path is required when sink.type=file',
                    key='sink.path',
                )
            )
        if not metadata.get('sink.format'):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='sink.format is required when sink.type=file',
                    key='sink.format',
                )
            )
    if sink_type in ('s3', 'oss', 'ftp'):
        if not metadata.get('sink.uri'):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='sink.uri is required when sink.type={0}'.format(sink_type),
                    key='sink.uri',
                )
            )
        if not metadata.get('sink.format'):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='sink.format is required when sink.type={0}'.format(sink_type),
                    key='sink.format',
                )
            )
    if sink_type in ('duckdb', 'dolphindb', 'rdbms') and not metadata.get('sink.table'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='sink.table is required when sink.type={0}'.format(sink_type),
                key='sink.table',
            )
        )
    if sink_type == 'memmap':
        if not metadata.get('sink.path'):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='sink.path is required when sink.type=memmap',
                    key='sink.path',
                )
            )
        issues.extend(_validate_memmap_semantics(metadata))
    return issues


def _validate_memmap_semantics(metadata: Mapping[str, object]) -> list:
    """Validate memmap semantics."""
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
    if offset is not None and (
        not isinstance(offset, int) or isinstance(offset, bool) or offset < 0
    ):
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
    shard_rows = metadata.get('memmap.shard.rows')
    if shard_rows is not None and (
        not isinstance(shard_rows, int) or isinstance(shard_rows, bool) or shard_rows <= 0
    ):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.shard.rows must be a positive integer',
                key='memmap.shard.rows',
            )
        )
    return issues


def _validate_checkpoint_semantics(metadata: Mapping[str, object]) -> list:
    """Validate checkpoint semantics."""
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
    """Validate cache semantics."""
    issues = []
    if 'cache.ttl_s' in metadata:
        ttl = metadata.get('cache.ttl_s')
        if isinstance(ttl, int) and not isinstance(ttl, bool) and ttl <= 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='cache.ttl_s must be positive',
                    key='cache.ttl_s',
                )
            )
    return issues


def _validate_observability_semantics(metadata: Mapping[str, object]) -> list:
    """Validate observability semantics."""
    issues = []
    if 'obs.volume.min' in metadata and 'obs.volume.max' in metadata:
        min_val = metadata.get('obs.volume.min')
        max_val = metadata.get('obs.volume.max')
        if (
            isinstance(min_val, int)
            and isinstance(max_val, int)
            and not isinstance(min_val, bool)
            and not isinstance(max_val, bool)
            and min_val > max_val
        ):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='obs.volume.min cannot exceed obs.volume.max',
                    key='obs.volume.min',
                )
            )
    return issues
