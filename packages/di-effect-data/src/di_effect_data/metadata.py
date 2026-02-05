"""Metadata registry and validation helpers for pipeline DSL."""

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from pyrsistent import pmap
from pyrsistent.typing import PMap
from typing_extensions import Final

from di_effect_compat.patches import frozen
from di_effect_compat.patches import files
from di_effect_compat.patches import tomllib
from di_effect_core.normalize import normalize_choice
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.normalize import normalize_str_sequence
from di_effect_core.policy import PolicyContext
from di_effect_core.policy import PolicyEngine
from di_effect_core.policy import PolicyRule
from di_effect_core.validation import issue

__all__ = [
    'LEVEL_ERROR',
    'LEVEL_WARNING',
    'RegistryKey',
    'RegistryProfile',
    'MetadataRegistry',
    'DEFAULT_METADATA_REGISTRY',
    'DEFAULT_POLICY_ENGINE',
    'ALLOW_ALL_METADATA_REGISTRY',
    'is_valid_metadata_key',
    'merge_metadata',
    'load_policy_registry',
    'validate_metadata',
]

LEVEL_ERROR: Final[str] = 'error'
LEVEL_WARNING: Final[str] = 'warning'

_ALLOWED_SCOPES: Final[Tuple[str, ...]] = ('pipeline', 'step')
_ALLOWED_TYPES: Final[Tuple[str, ...]] = (
    'str',
    'int',
    'float',
    'bool',
    'dict',
    'list[str]',
    'enum',
)

_REGISTRY_PACKAGE: Final[str] = 'di_effect_data.policy'
_REGISTRY_FILE: Final[str] = 'registry.toml'


@frozen
class RegistryKey:
    """Schema for a single policy metadata key."""

    key: str
    scope: str
    type: str
    purpose: str
    example: Any
    enum: Tuple[str, ...] = ()


@frozen
class RegistryProfile:
    """Validation profile with required keys."""

    name: str
    required: Tuple[str, ...] = ()


@frozen
class MetadataRegistry:
    """Policy registry loaded from TOML."""

    version: str
    keys: Mapping[str, RegistryKey]
    profiles: Mapping[str, RegistryProfile]
    allow_all: bool = False

    def get_key(self, key: str) -> Optional[RegistryKey]:
        return self.keys.get(key)

    def get_profile(self, name: str) -> Optional[RegistryProfile]:
        return self.profiles.get(name)

    def validate(
        self,
        metadata: Optional[Mapping[str, object]],
        *,
        strict: bool = False,
        scope: Optional[str] = None,
        profile: Optional[str] = None,
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        return validate_metadata(
            metadata,
            registry=self,
            strict=strict,
            scope=scope,
            profile=profile,
            policy_engine=policy_engine,
        )

    @classmethod
    def from_mapping(cls, data: Mapping[str, object], *, allow_all: bool = False) -> 'MetadataRegistry':
        mapping = _ensure_mapping(data, 'policy registry must be a mapping')
        version = _parse_version(mapping)
        profiles = _parse_profiles(mapping)
        keys = _parse_keys(mapping)
        _validate_profile_requirements(profiles, keys)
        return cls(version=version, keys=keys, profiles=profiles, allow_all=allow_all)

    @classmethod
    def allow_all_registry(cls) -> 'MetadataRegistry':
        return cls(version='0', keys={}, profiles={}, allow_all=True)


def is_valid_metadata_key(key: str) -> bool:
    """Return True if the key is dot-separated and lower-case."""
    if not key or not isinstance(key, str):
        return False
    if key != key.lower():
        return False
    if '.' not in key:
        return False
    if key.startswith('.') or key.endswith('.'):
        return False
    parts = key.split('.')
    return all(parts)


def _ensure_mapping(value: object, message: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError(message)
    return value


def _ensure_sequence(value: object, message: str) -> Sequence[object]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise TypeError(message)
    return value


def _parse_version(data: Mapping[str, object]) -> str:
    return normalize_non_empty_str(data.get('version'), field='policy registry version')


def _normalize_scope(scope: object, key: str) -> str:
    return normalize_choice(
        scope,
        field=f"policy registry key '{key}' scope",
        allowed=_ALLOWED_SCOPES,
        missing_message=f"policy registry key '{key}' must include a scope",
        invalid_message=f"policy registry key '{key}' has invalid scope '{{value}}'",
    )


def _normalize_type(type_name: object, key: str) -> str:
    return normalize_choice(
        type_name,
        field=f"policy registry key '{key}' type",
        allowed=_ALLOWED_TYPES,
        missing_message=f"policy registry key '{key}' must include a type",
        invalid_message=f"policy registry key '{key}' has invalid type '{{value}}'",
    )


def _normalize_enum(enum_values: object, type_name: str, key: str) -> Tuple[str, ...]:
    if type_name != 'enum':
        if enum_values:
            raise ValueError(f"policy registry key '{key}' should not define enum values")
        return ()
    values = normalize_str_sequence(
        _ensure_sequence(enum_values, f"policy registry key '{key}' enum must be a list"),
        field=f"policy registry key '{key}' enum value",
    )
    if not values:
        raise ValueError(f"policy registry key '{key}' enum values cannot be empty")
    return values


def _parse_profiles(data: Mapping[str, object]) -> Dict[str, RegistryProfile]:
    raw_profiles = _ensure_mapping(data.get('profiles', {}), 'policy registry profiles must be a mapping')
    profiles: Dict[str, RegistryProfile] = {}
    for name, payload in raw_profiles.items():
        profile_name = normalize_non_empty_str(name, field='policy registry profile name')
        payload_map = _ensure_mapping(payload, f"policy registry profile '{profile_name}' must be a mapping")
        required = _ensure_sequence(
            payload_map.get('required', []),
            f"policy registry profile '{profile_name}' required must be a list",
        )
        required_keys = normalize_str_sequence(
            required,
            field=f"policy registry profile '{profile_name}' required key",
        )
        profiles[profile_name] = RegistryProfile(name=profile_name, required=required_keys)
    return profiles


def _parse_keys(data: Mapping[str, object]) -> Dict[str, RegistryKey]:
    raw_keys = _ensure_sequence(data.get('keys'), 'policy registry keys must be a list')
    keys: Dict[str, RegistryKey] = {}
    for entry in raw_keys:
        entry_map = _ensure_mapping(entry, 'policy registry key entries must be mappings')
        key = entry_map.get('key')
        scope = entry_map.get('scope')
        type_name = entry_map.get('type')
        purpose = entry_map.get('purpose')
        example = entry_map.get('example')
        enum_values = entry_map.get('enum', ())

        key = normalize_non_empty_str(key, field='policy registry key')
        if not is_valid_metadata_key(key):
            raise ValueError(f"policy registry key '{key}' is not lower-case and dot-separated")
        if key in keys:
            raise ValueError(f"policy registry key '{key}' is duplicated")

        scope = _normalize_scope(scope, key)
        type_name = _normalize_type(type_name, key)

        purpose = normalize_non_empty_str(
            purpose,
            field=f"policy registry key '{key}' purpose",
        )

        enum_tuple = _normalize_enum(enum_values, type_name, key)
        keys[key] = RegistryKey(
            key=key,
            scope=scope,
            type=type_name,
            purpose=purpose,
            example=example,
            enum=enum_tuple,
        )
    return keys


def _validate_profile_requirements(
    profiles: Mapping[str, RegistryProfile],
    keys: Mapping[str, RegistryKey],
) -> None:
    for profile in profiles.values():
        for required_key in profile.required:
            if required_key not in keys:
                raise ValueError(
                    f"profile '{profile.name}' requires unknown key '{required_key}'"
                )


def load_policy_registry(path: Optional[str] = None) -> MetadataRegistry:
    """Load policy registry from TOML."""
    if path:
        with open(path, 'rb') as handle:
            data = tomllib.load(handle)
    else:
        with files(_REGISTRY_PACKAGE).joinpath(_REGISTRY_FILE).open('rb') as handle:
            data = tomllib.load(handle)
    return MetadataRegistry.from_mapping(data)


def merge_metadata(
    pipeline_meta: Optional[Mapping[str, object]],
    step_meta: Optional[Mapping[str, object]],
    defaults: Optional[Mapping[str, object]] = None,
) -> PMap[str, object]:
    """Merge metadata with step overrides and optional defaults."""
    merged = {}
    if defaults:
        merged.update(defaults)
    if pipeline_meta:
        merged.update(pipeline_meta)
    if step_meta:
        merged.update(step_meta)
    return pmap(merged)


def validate_metadata(
    metadata: Optional[Mapping[str, object]],
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    scope: Optional[str] = None,
    profile: Optional[str] = None,
    policy_engine: Optional[PolicyEngine] = None,
) -> list:
    """Validate metadata keys, types, and policy semantics."""
    issues = []
    if not metadata:
        return issues

    registry = registry or DEFAULT_METADATA_REGISTRY

    if scope is not None and scope not in _ALLOWED_SCOPES:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"metadata scope '{scope}' is invalid",
            )
        )
        return issues

    for key, value in metadata.items():
        if not isinstance(key, str):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='metadata key must be a string',
                    key=str(key),
                )
            )
            continue
        if not is_valid_metadata_key(key):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='metadata key must be lower-case and dot-separated',
                    key=key,
                )
            )
            continue

        if registry.allow_all:
            continue

        registry_key = registry.get_key(key)
        if registry_key is None:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message='metadata key not registered',
                    key=key,
                )
            )
            continue

        if scope is not None and registry_key.scope != scope:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=f"metadata key not allowed for '{scope}' scope",
                    key=key,
                )
            )

        type_error = _validate_value_type(key, value, registry_key)
        if type_error:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=type_error,
                    key=key,
                )
            )

    if profile:
        issues.extend(_validate_required_keys(metadata, registry, profile, strict, scope))

    issues.extend(
        validate_policy_semantics(
            metadata,
            scope=scope,
            strict=strict,
            policy_engine=policy_engine,
        )
    )
    return issues


def _validate_required_keys(
    metadata: Mapping[str, object],
    registry: MetadataRegistry,
    profile: str,
    strict: bool,
    scope: Optional[str],
) -> list:
    issues = []
    selected = registry.get_profile(profile)
    if selected is None:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"validation profile '{profile}' is not registered",
            )
        )
        return issues

    for key in selected.required:
        reg_key = registry.get_key(key)
        if reg_key is None:
            continue
        if scope is not None and reg_key.scope != scope:
            continue
        if key not in metadata:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message=f"missing required metadata key '{key}'",
                    key=key,
                )
            )
    return issues


def _validate_value_type(key: str, value: object, registry_key: RegistryKey) -> Optional[str]:
    validator = _TYPE_VALIDATORS.get(registry_key.type)
    if validator is None:
        return f"metadata '{key}' has unsupported type '{registry_key.type}'"
    return validator(key, value, registry_key)


def _validate_str_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, str):
        return f"metadata '{key}' must be a string"
    return None


def _validate_bool_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, bool):
        return f"metadata '{key}' must be a boolean"
    return None


def _validate_int_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, int) or isinstance(value, bool):
        return f"metadata '{key}' must be an integer"
    return None


def _validate_float_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return f"metadata '{key}' must be a number"
    return None


def _validate_dict_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, Mapping):
        return f"metadata '{key}' must be a mapping"
    return None


def _validate_list_str_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, (list, tuple)):
        return f"metadata '{key}' must be a list of strings"
    if not all(isinstance(item, str) for item in value):
        return f"metadata '{key}' must be a list of strings"
    return None


def _validate_enum_type(key: str, value: object, registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, str):
        return f"metadata '{key}' must be a string"
    if registry_key.enum and value not in registry_key.enum:
        return "metadata '{}' must be one of {}".format(key, ', '.join(registry_key.enum))
    return None


_TYPE_VALIDATORS: Final[Dict[str, Any]] = {
    'str': _validate_str_type,
    'bool': _validate_bool_type,
    'int': _validate_int_type,
    'float': _validate_float_type,
    'dict': _validate_dict_type,
    'list[str]': _validate_list_str_type,
    'enum': _validate_enum_type,
}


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
                message=f'source.uri is required when source.type={source_type}',
                key='source.uri',
            )
        )
    if source_type in ('file', 'ftp', 's3', 'oss', 'binlog') and not metadata.get('source.format'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f'source.format is required when source.type={source_type}',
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
                    message=f'sink.uri is required when sink.type={sink_type}',
                    key='sink.uri',
                )
            )
        if not metadata.get('sink.format'):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=f'sink.format is required when sink.type={sink_type}',
                    key='sink.format',
                )
            )
    if sink_type in ('duckdb', 'dolphindb', 'rdbms') and not metadata.get('sink.table'):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f'sink.table is required when sink.type={sink_type}',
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
    if shard_rows is not None and (not isinstance(shard_rows, int) or isinstance(shard_rows, bool) or shard_rows <= 0):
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


DEFAULT_METADATA_REGISTRY = load_policy_registry()
ALLOW_ALL_METADATA_REGISTRY = MetadataRegistry.allow_all_registry()
