"""Repo root layout policy helpers.

Responsibility: Load repo-root allowlist policy from TOML.
Usage: Import policy constants in repo-root layout checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    REPO_ROOT_ALLOWED_DIRS: tuple[str, ...]
    REPO_ROOT_ALLOWED_FILES: tuple[str, ...]
    REPO_ROOT_ENTRY_GROUPS: dict[str, str]
    _REPO_ROOT_GROUP_ADMISSION_RULES: dict[str, str]
    _REPO_ROOT_GROUP_ORDER: tuple[str, ...]
    REPO_ROOT_GROUP_SUMMARIES: dict[str, str]
    _REPO_ROOT_LOCAL_HOST_STATE_ADMISSION: str
    REPO_ROOT_LOCAL_HOST_STATE_DIRS: tuple[str, ...]
    _REPO_ROOT_LOCAL_HOST_STATE_SUMMARY: str
    _REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_ADMISSION: str
    REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS: tuple[str, ...]
    _REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_SUMMARY: str
    REPO_ROOT_REQUIRED_ENTRYPOINT_READMES: tuple[str, ...]
    REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT_LAYOUT_POLICY_ENV = 'DI_EFFECT_REPO_ROOT_LAYOUT_POLICY_PATH'
_REPO_ROOT_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/repo_root_layout.toml')
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'REPO_ROOT_ALLOWED_DIRS',
    'REPO_ROOT_ALLOWED_FILES',
    'REPO_ROOT_ENTRY_GROUPS',
    '_REPO_ROOT_GROUP_ADMISSION_RULES',
    '_REPO_ROOT_GROUP_ORDER',
    'REPO_ROOT_GROUP_SUMMARIES',
    '_REPO_ROOT_LOCAL_HOST_STATE_ADMISSION',
    'REPO_ROOT_LOCAL_HOST_STATE_DIRS',
    '_REPO_ROOT_LOCAL_HOST_STATE_SUMMARY',
    '_REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_ADMISSION',
    'REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS',
    '_REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_SUMMARY',
    'REPO_ROOT_REQUIRED_ENTRYPOINT_READMES',
    'REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_root_entry_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item)
        if not token:
            continue
        if '/' in token or '\\' in token:
            raise ValueError(f'Root entry names must not contain path separators: {token!r}')
        if token in seen:
            continue
        seen.add(token)
        values.append(token)
    return tuple(values)


def _require_nonempty_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = raw.strip()
    if not value:
        raise ValueError(f'Expected {field} non-empty string')
    return value


def _parse_required_entrypoint_readmes(raw: object) -> tuple[str, ...]:
    values = require_string_tuple(
        raw,
        field='repo_root.required_entrypoint_readmes',
        normalize_paths=True,
        dedupe=True,
    )
    for value in values:
        if '/' not in value or not value.endswith('/README.md'):
            message = (
                'repo_root.required_entrypoint_readmes entries must be '
                f'<dir>/README.md paths: {value!r}'
            )
            raise ValueError(message)
    return values


def _parse_required_project_surface_files(
    raw: object,
    *,
    allowed_files: tuple[str, ...],
) -> tuple[str, ...]:
    values = _as_root_entry_tuple(raw)
    allowed = frozenset(allowed_files)
    missing = sorted(value for value in values if value not in allowed)
    if missing:
        message = 'repo_root.required_project_surface_files entries must be allowed root files: {}'.format(
            ', '.join(missing)
        )
        raise ValueError(message)
    return values


def _parse_root_groups(
    raw: object,
    *,
    allowed_entries: tuple[str, ...],
) -> tuple[tuple[str, ...], dict[str, str], dict[str, str], dict[str, str]]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected root_groups table, got {type(raw).__name__}')
    raw_mapping = mapping_or_empty(raw)

    order = require_string_tuple(
        raw_mapping.get('order', []),
        field='root_groups.order',
        dedupe=True,
    )
    if not order:
        raise ValueError('root_groups.order must not be empty')

    allowed = frozenset(allowed_entries)
    entry_groups: dict[str, str] = {}
    summaries: dict[str, str] = {}
    admission_rules: dict[str, str] = {}

    for group_name in order:
        group_payload = raw_mapping.get(group_name)
        if not isinstance(group_payload, dict):
            message = f'Expected root_groups.{group_name} table, got {type(group_payload).__name__}'
            raise TypeError(message)
        group_mapping = mapping_or_empty(group_payload)
        summaries[group_name] = _require_nonempty_string(
            group_mapping.get('summary'),
            field=f'root_groups.{group_name}.summary',
        )
        admission_rules[group_name] = _require_nonempty_string(
            group_mapping.get('admission'),
            field=f'root_groups.{group_name}.admission',
        )
        entries = _as_root_entry_tuple(group_mapping.get('entries'))
        if not entries:
            message = f'root_groups.{group_name}.entries must not be empty'
            raise ValueError(message)
        for entry in entries:
            if entry not in allowed:
                message = (
                    f'root_groups.{group_name}.entries references non-allowed root entry: {entry!r}'
                )
                raise ValueError(message)
            previous = entry_groups.get(entry)
            if previous is not None:
                message = f'root entry {entry!r} appears in both root_groups.{previous} and root_groups.{group_name}'
                raise ValueError(message)
            entry_groups[entry] = group_name

    missing_entries = sorted(allowed.difference(entry_groups))
    if missing_entries:
        message = 'root_groups coverage is incomplete; missing entries: {}'.format(
            ', '.join(missing_entries)
        )
        raise ValueError(message)
    return order, summaries, admission_rules, entry_groups


def _parse_local_root_runtime_exceptions(raw: object) -> tuple[tuple[str, ...], str, str]:
    if not isinstance(raw, dict):
        message = f'Expected local_root_runtime_exceptions table, got {type(raw).__name__}'
        raise TypeError(message)
    raw_mapping = mapping_or_empty(raw)
    ignored_dirs = _as_root_entry_tuple(raw_mapping.get('ignored_dirs'))
    if not ignored_dirs:
        raise ValueError('local_root_runtime_exceptions.ignored_dirs must not be empty')
    for value in ignored_dirs:
        if not value.startswith('.'):
            message = f'local_root_runtime_exceptions.ignored_dirs must be hidden root directories: {value!r}'
            raise ValueError(message)
    summary = _require_nonempty_string(
        raw_mapping.get('summary'),
        field='local_root_runtime_exceptions.summary',
    )
    admission = _require_nonempty_string(
        raw_mapping.get('admission'),
        field='local_root_runtime_exceptions.admission',
    )
    return ignored_dirs, summary, admission


def _parse_local_root_host_state(raw: object) -> tuple[tuple[str, ...], str, str]:
    if not isinstance(raw, dict):
        message = f'Expected local_root_host_state table, got {type(raw).__name__}'
        raise TypeError(message)
    raw_mapping = mapping_or_empty(raw)
    ignored_dirs = _as_root_entry_tuple(raw_mapping.get('ignored_dirs'))
    if not ignored_dirs:
        raise ValueError('local_root_host_state.ignored_dirs must not be empty')
    for value in ignored_dirs:
        if not value.startswith('.'):
            message = (
                f'local_root_host_state.ignored_dirs must be hidden root directories: {value!r}'
            )
            raise ValueError(message)
    summary = _require_nonempty_string(
        raw_mapping.get('summary'),
        field='local_root_host_state.summary',
    )
    admission = _require_nonempty_string(
        raw_mapping.get('admission'),
        field='local_root_host_state.admission',
    )
    return ignored_dirs, summary, admission


def _apply_payload(namespace: dict[str, object], payload: object) -> None:
    module_globals = namespace
    payload_mapping = mapping_or_empty(payload)
    repo_root = mapping_or_empty(payload_mapping.get('repo_root'))
    allowed_dirs = _as_root_entry_tuple(repo_root.get('allowed_dirs'))
    allowed_files = _as_root_entry_tuple(repo_root.get('allowed_files'))
    allowed_entries = (*allowed_dirs, *allowed_files)
    required_readmes = _parse_required_entrypoint_readmes(
        repo_root.get('required_entrypoint_readmes', [])
    )
    required_project_surfaces = _parse_required_project_surface_files(
        repo_root.get('required_project_surface_files', []),
        allowed_files=allowed_files,
    )
    group_order, group_summaries, admission_rules, entry_groups = _parse_root_groups(
        payload_mapping.get('root_groups', {}),
        allowed_entries=allowed_entries,
    )
    (
        local_runtime_exception_dirs,
        local_runtime_exception_summary,
        local_runtime_exception_admission,
    ) = _parse_local_root_runtime_exceptions(
        payload_mapping.get('local_root_runtime_exceptions', {})
    )
    local_host_state_dirs, local_host_state_summary, local_host_state_admission = (
        _parse_local_root_host_state(payload_mapping.get('local_root_host_state', {}))
    )
    overlap = sorted(set(local_runtime_exception_dirs).intersection(local_host_state_dirs))
    if overlap:
        message = 'local root ignored directories overlap between runtime exceptions and host state: {}'.format(
            ', '.join(overlap)
        )
        raise ValueError(message)
    collisions = sorted(
        name
        for name in tuple(local_runtime_exception_dirs) + tuple(local_host_state_dirs)
        if name in allowed_dirs
    )
    if collisions:
        message = 'ignored local root directories must not also appear in repo_root.allowed_dirs: {}'.format(
            ', '.join(collisions)
        )
        raise ValueError(message)

    module_globals['REPO_ROOT_ALLOWED_DIRS'] = allowed_dirs
    module_globals['REPO_ROOT_ALLOWED_FILES'] = allowed_files
    module_globals['REPO_ROOT_ENTRY_GROUPS'] = entry_groups
    module_globals['_REPO_ROOT_GROUP_ADMISSION_RULES'] = admission_rules
    module_globals['_REPO_ROOT_GROUP_ORDER'] = group_order
    module_globals['REPO_ROOT_GROUP_SUMMARIES'] = group_summaries
    module_globals['_REPO_ROOT_LOCAL_HOST_STATE_ADMISSION'] = local_host_state_admission
    module_globals['REPO_ROOT_LOCAL_HOST_STATE_DIRS'] = local_host_state_dirs
    module_globals['_REPO_ROOT_LOCAL_HOST_STATE_SUMMARY'] = local_host_state_summary
    module_globals['_REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_ADMISSION'] = (
        local_runtime_exception_admission
    )
    module_globals['REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS'] = local_runtime_exception_dirs
    module_globals['_REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_SUMMARY'] = local_runtime_exception_summary
    module_globals['REPO_ROOT_REQUIRED_ENTRYPOINT_READMES'] = required_readmes
    module_globals['REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES'] = required_project_surfaces


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_REPO_ROOT_LAYOUT_POLICY_ENV,
    default_rel=_REPO_ROOT_LAYOUT_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
