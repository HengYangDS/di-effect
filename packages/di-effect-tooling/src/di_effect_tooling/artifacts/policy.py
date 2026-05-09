"""Artifact policy objects for repo hygiene.

Responsibility: define canonical artifact directories and tool-state patterns.
Usage: import policy objects or path constants from `di_effect_tooling.artifacts.policy`.
Boundary: no filesystem mutation or policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

ARTIFACT_POLICY_ENV = 'DI_EFFECT_ARTIFACT_POLICY_PATH'
ARTIFACT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/artifacts.toml')
ARTIFACT_POLICY_PATH = ARTIFACT_POLICY_DEFAULT_PATH.as_posix()
_BUCKET_SCOPED_PATH_MIN_SEGMENTS = 2
VAR_POLICY = cast('_VarPolicy', None)
REPO_POLICY = cast('_RepoPolicy', None)
TOOLS_POLICY = cast('_ToolsPolicy', None)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _VarPolicy:
    """Canonical var-layout policy payload."""

    canonical_dirs: Tuple[str, ...]
    artifact_class_dirs: Tuple[str, ...]
    artifact_subdirs: Tuple[str, ...]
    evidence_root_files: Tuple[str, ...]
    group_admission_rules: Dict[str, str]
    group_order: Tuple[str, ...]
    group_summaries: Dict[str, str]
    report_root_files: Tuple[str, ...]
    report_singleton_files: Tuple[str, ...]
    report_subdirs: Tuple[str, ...]
    runtime_subject_dirs: Tuple[str, ...]
    top_level_groups: Dict[str, str]
    tools_subdirs: Tuple[str, ...]


@frozen
class _RepoPolicy:
    """Canonical repo-artifact cleanup policy payload."""

    cache_patterns: Tuple[str, ...]


@frozen
class _ToolsPolicy:
    """Canonical tool-state cleanup policy payload."""

    state_patterns: Tuple[str, ...]
    cache_patterns: Tuple[str, ...]


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if not token or token in seen:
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


def _require_dict_table(raw: object, *, field: str) -> dict:
    if isinstance(raw, dict):
        return raw
    raise TypeError(f'Expected {field} table, got {type(raw).__name__}')


def _validate_var_top_level_order(raw: dict) -> Tuple[str, ...]:
    order = _as_string_tuple(raw.get('group_order', []))
    if not order:
        raise ValueError('var.top_level.group_order must not be empty')
    if 'artifact_classes' not in order:
        raise ValueError('var.top_level.group_order must include artifact_classes')
    if 'runtime_subject_projections' not in order:
        raise ValueError('var.top_level.group_order must include runtime_subject_projections')
    return order


def _require_group_entries(raw: object, *, group_name: str) -> Tuple[str, ...]:
    entries = _as_string_tuple(raw)
    if entries:
        return entries
    raise ValueError(f'var.top_level.{group_name}.entries must not be empty')


def _bind_var_top_level_entry(
    entry: str,
    *,
    group_name: str,
    allowed: FrozenSet[str],
    entry_groups: Dict[str, str],
) -> None:
    if entry not in allowed:
        raise ValueError(
            f'var.top_level.{group_name}.entries references non-canonical dir: {entry!r}'
        )
    previous = entry_groups.get(entry)
    if previous is not None:
        raise ValueError(
            f'var canonical dir {entry!r} appears in both '
            f'var.top_level.{previous} and var.top_level.{group_name}'
        )
    entry_groups[entry] = group_name


def _collect_var_top_level_group(
    raw: dict,
    group_name: str,
    *,
    allowed: FrozenSet[str],
    entry_groups: Dict[str, str],
    summaries: Dict[str, str],
    admission_rules: Dict[str, str],
) -> None:
    field = f'var.top_level.{group_name}'
    group_payload = _require_dict_table(raw.get(group_name), field=field)
    summaries[group_name] = _require_nonempty_string(
        group_payload.get('summary'),
        field=f'{field}.summary',
    )
    admission_rules[group_name] = _require_nonempty_string(
        group_payload.get('admission'),
        field=f'{field}.admission',
    )
    for entry in _require_group_entries(group_payload.get('entries', []), group_name=group_name):
        _bind_var_top_level_entry(
            entry,
            group_name=group_name,
            allowed=allowed,
            entry_groups=entry_groups,
        )


def _validate_var_top_level_coverage(
    allowed: FrozenSet[str],
    entry_groups: Dict[str, str],
) -> None:
    missing_entries = sorted(allowed.difference(entry_groups))
    if missing_entries:
        message = 'var.top_level coverage is incomplete; missing dirs: {}'.format(
            ', '.join(missing_entries)
        )
        raise ValueError(message)


def _parse_var_top_level(
    raw: object,
    *,
    canonical_dirs: Tuple[str, ...],
) -> Tuple[Tuple[str, ...], Dict[str, str], Dict[str, str], Dict[str, str]]:
    table = _require_dict_table(raw, field='var.top_level')
    order = _validate_var_top_level_order(table)
    allowed = frozenset(canonical_dirs)
    entry_groups: Dict[str, str] = {}
    summaries: Dict[str, str] = {}
    admission_rules: Dict[str, str] = {}
    for group_name in order:
        _collect_var_top_level_group(
            table,
            group_name,
            allowed=allowed,
            entry_groups=entry_groups,
            summaries=summaries,
            admission_rules=admission_rules,
        )
    _validate_var_top_level_coverage(allowed, entry_groups)
    return order, summaries, admission_rules, entry_groups


def _parse_report_singleton_files(
    raw: object,
    *,
    report_subdirs: Tuple[str, ...],
) -> Tuple[str, ...]:
    values = _as_string_tuple(raw)
    allowed_roots = frozenset(report_subdirs)
    for item in values:
        parts = tuple(part for part in item.split('/') if part)
        if len(parts) < _BUCKET_SCOPED_PATH_MIN_SEGMENTS:
            message = f'var.reports.singleton_files entries must be bucket-scoped paths: {item!r}'
            raise ValueError(message)
        if parts[0] not in allowed_roots:
            message = f'var.reports.singleton_files references unregistered report bucket: {item!r}'
            raise ValueError(message)
    return values


def _build_var_policy(payload: dict) -> _VarPolicy:
    var = payload['var']
    canonical_dirs = _as_string_tuple(var['canonical_dirs'])
    artifact_subdirs = _as_string_tuple(var['artifact_subdirs'])
    group_order, group_summaries, admission_rules, top_level_groups = _parse_var_top_level(
        var.get('top_level', {}),
        canonical_dirs=canonical_dirs,
    )
    reports = _require_dict_table(payload.get('var', {}).get('reports', {}), field='var.reports')
    report_root_files = _as_string_tuple(reports.get('root_files', []))
    report_subdirs = _as_string_tuple(reports.get('subdirs', []))
    report_singleton_files = _parse_report_singleton_files(
        reports.get('singleton_files', []),
        report_subdirs=report_subdirs,
    )
    evidence = _require_dict_table(payload.get('var', {}).get('evidence', {}), field='var.evidence')
    tools = _require_dict_table(payload.get('var', {}).get('tools', {}), field='var.tools')
    return _VarPolicy(
        canonical_dirs=canonical_dirs,
        artifact_class_dirs=tuple(
            name for name in canonical_dirs if top_level_groups.get(name) == 'artifact_classes'
        ),
        artifact_subdirs=artifact_subdirs,
        evidence_root_files=_as_string_tuple(evidence.get('root_files', [])),
        group_admission_rules=admission_rules,
        group_order=group_order,
        group_summaries=group_summaries,
        report_root_files=report_root_files,
        report_singleton_files=report_singleton_files,
        report_subdirs=report_subdirs,
        runtime_subject_dirs=tuple(
            name
            for name in canonical_dirs
            if top_level_groups.get(name) == 'runtime_subject_projections'
        ),
        top_level_groups=top_level_groups,
        tools_subdirs=_as_string_tuple(tools.get('subdirs', [])),
    )


def _build_repo_policy(payload: dict) -> _RepoPolicy:
    repo = _require_dict_table(payload.get('repo', {}), field='repo')
    return _RepoPolicy(cache_patterns=_as_string_tuple(repo.get('cache_patterns', [])))


def _build_tools_policy(payload: dict) -> _ToolsPolicy:
    tools = _require_dict_table(payload.get('tools', {}), field='tools')
    return _ToolsPolicy(
        state_patterns=_as_string_tuple(tools.get('state_patterns', [])),
        cache_patterns=_as_string_tuple(tools.get('cache_patterns', [])),
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=ARTIFACT_POLICY_ENV,
    default_rel=ARTIFACT_POLICY_DEFAULT_PATH,
)
globals()['VAR_POLICY'] = _build_var_policy(_POLICY_PAYLOAD)
globals()['REPO_POLICY'] = _build_repo_policy(_POLICY_PAYLOAD)
globals()['TOOLS_POLICY'] = _build_tools_policy(_POLICY_PAYLOAD)
