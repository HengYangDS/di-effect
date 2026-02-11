"""Policy semantics validation for metadata."""

from typing import Mapping
from typing import Optional

from di_effect_core.policy import PolicyContext
from di_effect_core.policy import PolicyEngine
from di_effect_core.policy import PolicyRule
from di_effect_core.validation import issue

from di_effect_data.metadata_registry import LEVEL_ERROR
from di_effect_data.metadata_registry import LEVEL_WARNING

__all__ = [
    'DEFAULT_POLICY_ENGINE',
    'validate_policy_semantics',
]


def _policy_pipeline_rule(context: PolicyContext) -> list:
    return _validate_pipeline_semantics(context.data, context.strict)


def _policy_step_rule(context: PolicyContext) -> list:
    return _validate_step_semantics(context.data, context.strict)


DEFAULT_POLICY_ENGINE = PolicyEngine((
    PolicyRule(
        name='pipeline_semantics',
        scopes=('pipeline',),
        handler=_policy_pipeline_rule,
    ),
    PolicyRule(
        name='step_semantics',
        scopes=('step',),
        handler=_policy_step_rule,
    ),
))


def validate_policy_semantics(
    metadata: Mapping[str, object],
    *,
    scope: Optional[str],
    strict: bool = False,
    policy_engine: Optional[PolicyEngine] = None,
) -> list:
    """Apply semantic validation rules for policy metadata."""
    if not metadata:
        return []
    engine = policy_engine or DEFAULT_POLICY_ENGINE
    context = PolicyContext(data=metadata, scope=scope, strict=strict)
    return list(engine.evaluate(context))


def _validate_pipeline_semantics(metadata: Mapping[str, object], strict: bool) -> list:
    issues = []
    trigger_type = metadata.get('trigger.type')
    trigger_source = metadata.get('trigger.source')
    trigger_event = metadata.get('trigger.event')

    if trigger_type == 'event':
        if not trigger_source:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='trigger.source is required when trigger.type=event',
                    key='trigger.source',
                )
            )
        if not trigger_event:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='trigger.event is required when trigger.type=event',
                    key='trigger.event',
                )
            )
    elif trigger_event:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='trigger.event requires trigger.type=event',
                key='trigger.event',
            )
        )

    backfill_keys = (
        'backfill.max_runs',
        'backfill.dedup_key',
        'backfill.late_policy',
    )
    has_backfill = any(key in metadata for key in backfill_keys)
    backfill_window = metadata.get('backfill.window')
    backfill_event_window = metadata.get('backfill.event_window')
    if trigger_type == 'event' and backfill_window and backfill_event_window:
        level = LEVEL_ERROR if strict else LEVEL_WARNING
        issues.append(
            issue(
                level=level,
                message='backfill.event_window overrides backfill.window when trigger.type=event',
                key='backfill.event_window',
            )
        )
    if has_backfill and not (backfill_window or backfill_event_window):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='backfill.window or backfill.event_window is required when backfill policies are set',
                key='backfill.window',
            )
        )
    if backfill_event_window and trigger_type != 'event':
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='backfill.event_window requires trigger.type=event',
                key='backfill.event_window',
            )
        )
    if metadata.get('backfill.dedup_key') and not backfill_event_window:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='backfill.dedup_key requires backfill.event_window',
                key='backfill.dedup_key',
            )
        )
    if 'backfill.max_runs' in metadata:
        max_runs = metadata.get('backfill.max_runs')
        if isinstance(max_runs, int) and not isinstance(max_runs, bool) and max_runs <= 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='backfill.max_runs must be positive',
                    key='backfill.max_runs',
                )
            )

    if 'lifecycle.retention_days' in metadata:
        retention = metadata.get('lifecycle.retention_days')
        if isinstance(retention, int) and not isinstance(retention, bool) and retention <= 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='lifecycle.retention_days must be positive',
                    key='lifecycle.retention_days',
                )
            )

    return issues


def _validate_step_semantics(metadata: Mapping[str, object], _strict: bool) -> list:
    issues = []
    issues.extend(_validate_sql_semantics(metadata))
    issues.extend(_validate_ddb_semantics(metadata))
    issues.extend(_validate_source_semantics(metadata))
    issues.extend(_validate_sink_semantics(metadata))
    issues.extend(_validate_checkpoint_semantics(metadata))
    issues.extend(_validate_cache_semantics(metadata))
    issues.extend(_validate_observability_semantics(metadata))
    return issues


def _validate_sql_semantics(metadata: Mapping[str, object]) -> list:
    issues = []
    sql_path = metadata.get('sql.path')
    sql_dialect = metadata.get('sql.dialect')
    sql_mode = metadata.get('sql.mode')
    if sql_path and not sql_dialect:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='sql.dialect is required when sql.path is set',
                key='sql.dialect',
            )
        )
    if sql_dialect and not sql_path:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='sql.path is required when sql.dialect is set',
                key='sql.path',
            )
        )
    if sql_mode and not sql_path:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='sql.mode requires sql.path',
                key='sql.mode',
            )
        )
    return issues


def _validate_ddb_semantics(metadata: Mapping[str, object]) -> list:
    issues = []
    ddb_script = metadata.get('ddb.script.path')
    ddb_target = metadata.get('ddb.target.table')
    if ddb_script and not ddb_target:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='ddb.target.table is required when ddb.script.path is set',
                key='ddb.target.table',
            )
        )
    if ddb_target and not ddb_script:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='ddb.script.path is required when ddb.target.table is set',
                key='ddb.script.path',
            )
        )
    return issues


def _validate_source_semantics(metadata: Mapping[str, object]) -> list:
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
    if source_type == 'rdbms' and not (metadata.get('sql.path') or metadata.get('source.table')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.table or sql.path is required when source.type=rdbms',
                key='source.table',
            )
        )
    if source_type == 'duckdb' and not (metadata.get('sql.path') or metadata.get('source.table')):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='source.table or sql.path is required when source.type=duckdb',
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
    if source_type == 'dolphindb' and not metadata.get('ddb.script.path'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='ddb.script.path is required when source.type=dolphindb',
                key='ddb.script.path',
            )
        )
    if source_type == 'memmap':
        issues.extend(_validate_memmap_semantics(metadata))
    return issues


def _validate_sink_semantics(metadata: Mapping[str, object]) -> list:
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
    if offset is not None and (not isinstance(offset, int) or isinstance(offset, bool) or offset < 0):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='memmap.offset must be a non-negative integer',
                key='memmap.offset',
            )
        )
    layout = metadata.get('memmap.layout')
    if layout is not None:
        if not isinstance(layout, str) or layout not in ('file', 'dir'):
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
