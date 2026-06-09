"""Artifact policy objects for repo hygiene.

Responsibility: define canonical artifact directories and tool-state patterns.
Usage: import policy objects or path constants from `di_effect_tooling.artifacts.policy`.
Boundary: no filesystem mutation or policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

from attrs import frozen

from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

ARTIFACT_POLICY_ENV = 'DI_EFFECT_ARTIFACT_POLICY_PATH'
ARTIFACT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/artifacts.toml')
ARTIFACT_POLICY_PATH = ARTIFACT_POLICY_DEFAULT_PATH.as_posix()
_BUCKET_SCOPED_PATH_MIN_SEGMENTS = 2
_PLANNING_ARCHIVE_ROOT_MIN_SEGMENTS = 3
VAR_POLICY = cast('_VarPolicy', None)
REPO_POLICY = cast('_RepoPolicy', None)
TOOLS_POLICY = cast('_ToolsPolicy', None)
DOCS_POLICY = cast('_DocsPolicy', None)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _VarPolicy:
    canonical_dirs: tuple[str, ...]
    artifact_class_dirs: tuple[str, ...]
    artifact_subdirs: tuple[str, ...]
    evidence_root_files: tuple[str, ...]
    group_admission_rules: dict[str, str]
    group_order: tuple[str, ...]
    group_summaries: dict[str, str]
    report_root_files: tuple[str, ...]
    report_singleton_files: tuple[str, ...]
    report_subdirs: tuple[str, ...]
    runtime_subject_dirs: tuple[str, ...]
    top_level_groups: dict[str, str]
    tools_subdirs: tuple[str, ...]


@frozen
class _RepoPolicy:
    cache_patterns: tuple[str, ...]


@frozen
class _ToolsPolicy:
    state_patterns: tuple[str, ...]
    cache_patterns: tuple[str, ...]


@frozen
class _DocsArchiveRoot:
    path: str
    allowed_root_files: tuple[str, ...]


@frozen
class _DocsPolicy:
    source_root: str
    runtime_artifacts_root: str
    planning_archive_root: str
    top_level_entries: tuple[str, ...]
    forbidden_source_roots: tuple[str, ...]
    generated_views_root: str
    generated_reviewable_files: tuple[str, ...]
    meta_control_files: tuple[str, ...]
    meta_generated_projection_files: tuple[str, ...]
    archive_roots: tuple[_DocsArchiveRoot, ...]
    placeholder_names: tuple[str, ...]
    runtime_artifact_root_files: tuple[str, ...]
    runtime_artifact_root_dirs: tuple[str, ...]
    runtime_report_roots: tuple[str, ...]
    runtime_cache_root: str
    runtime_helper_output_by_residue: dict[str, str]


def _as_string_tuple(raw: object) -> tuple[str, ...]:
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


def _validate_var_top_level_order(raw: dict) -> tuple[str, ...]:
    order = _as_string_tuple(raw.get('group_order', []))
    if not order:
        raise ValueError('var.top_level.group_order must not be empty')
    if 'artifact_classes' not in order:
        raise ValueError('var.top_level.group_order must include artifact_classes')
    if 'runtime_subject_projections' not in order:
        raise ValueError('var.top_level.group_order must include runtime_subject_projections')
    return order


def _require_group_entries(raw: object, *, group_name: str) -> tuple[str, ...]:
    entries = _as_string_tuple(raw)
    if entries:
        return entries
    raise ValueError(f'var.top_level.{group_name}.entries must not be empty')


def _bind_var_top_level_entry(
    entry: str,
    *,
    group_name: str,
    allowed: frozenset[str],
    entry_groups: dict[str, str],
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
    allowed: frozenset[str],
    entry_groups: dict[str, str],
    summaries: dict[str, str],
    admission_rules: dict[str, str],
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
    allowed: frozenset[str],
    entry_groups: dict[str, str],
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
    canonical_dirs: tuple[str, ...],
) -> tuple[tuple[str, ...], dict[str, str], dict[str, str], dict[str, str]]:
    table = _require_dict_table(raw, field='var.top_level')
    order = _validate_var_top_level_order(table)
    allowed = frozenset(canonical_dirs)
    entry_groups: dict[str, str] = {}
    summaries: dict[str, str] = {}
    admission_rules: dict[str, str] = {}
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
    report_subdirs: tuple[str, ...],
) -> tuple[str, ...]:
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


def _parse_runtime_helper_outputs(raw: object) -> dict[str, str]:
    if not isinstance(raw, list):
        raise TypeError(
            f'Expected docs.generated_views.runtime_helper_outputs list, got {type(raw).__name__}'
        )
    mapping: dict[str, str] = {}
    for index, item in enumerate(raw):
        row = _require_dict_table(
            item,
            field=f'docs.generated_views.runtime_helper_outputs[{index}]',
        )
        residue_path = _require_nonempty_string(
            row.get('residue_path'),
            field=f'docs.generated_views.runtime_helper_outputs[{index}].residue_path',
        )
        output_path = _require_nonempty_string(
            row.get('output_path'),
            field=f'docs.generated_views.runtime_helper_outputs[{index}].output_path',
        )
        mapping[residue_path] = output_path
    return mapping


def _parse_docs_archive_roots(raw: object) -> tuple[_DocsArchiveRoot, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected docs.archive_roots list, got {type(raw).__name__}')
    roots = []
    seen = set()
    for index, item in enumerate(raw):
        row = _require_dict_table(item, field=f'docs.archive_roots[{index}]')
        path = _require_nonempty_string(row.get('path'), field=f'docs.archive_roots[{index}].path')
        if path in seen:
            raise ValueError(f'docs.archive_roots contains duplicate path: {path!r}')
        seen.add(path)
        roots.append(
            _DocsArchiveRoot(
                path=path,
                allowed_root_files=_as_string_tuple(row.get('allowed_root_files', [])),
            )
        )
    return tuple(roots)


def _docs_planning_archive_root(
    source_boundary: dict,
    *,
    archive_roots: tuple[_DocsArchiveRoot, ...],
) -> str:
    configured = source_boundary.get('planning_archive_root')
    if isinstance(configured, str) and configured.strip():
        return configured.strip()
    for archive_root in archive_roots:
        parts = Path(archive_root.path).parts
        if len(parts) >= _PLANNING_ARCHIVE_ROOT_MIN_SEGMENTS and parts[-2:] == (
            'planning',
            'archive',
        ):
            return archive_root.path
    raise ValueError(
        'docs.source_boundary.planning_archive_root or a docs.archive_roots planning archive '
        'entry is required'
    )


def _build_docs_policy(payload: dict) -> _DocsPolicy:
    docs = _require_dict_table(payload.get('docs', {}), field='docs')
    source_boundary = _require_dict_table(
        docs.get('source_boundary', {}),
        field='docs.source_boundary',
    )
    layout = _require_dict_table(docs.get('layout', {}), field='docs.layout')
    meta = _require_dict_table(docs.get('meta', {}), field='docs.meta')
    generated_views = _require_dict_table(
        docs.get('generated_views', {}),
        field='docs.generated_views',
    )
    runtime_artifacts = _require_dict_table(
        docs.get('runtime_artifacts', {}),
        field='docs.runtime_artifacts',
    )
    archive_roots = _parse_docs_archive_roots(docs.get('archive_roots', []))
    return _DocsPolicy(
        source_root=_require_nonempty_string(
            source_boundary.get('source_root'),
            field='docs.source_boundary.source_root',
        ),
        runtime_artifacts_root=_require_nonempty_string(
            source_boundary.get('runtime_artifacts_root'),
            field='docs.source_boundary.runtime_artifacts_root',
        ),
        planning_archive_root=_docs_planning_archive_root(
            source_boundary,
            archive_roots=archive_roots,
        ),
        top_level_entries=_as_string_tuple(layout.get('top_level_entries', [])),
        forbidden_source_roots=_as_string_tuple(source_boundary.get('forbidden_source_roots', [])),
        generated_views_root=_require_nonempty_string(
            generated_views.get('root'),
            field='docs.generated_views.root',
        ),
        generated_reviewable_files=_as_string_tuple(generated_views.get('reviewable_files', [])),
        meta_control_files=_as_string_tuple(meta.get('control_files', [])),
        meta_generated_projection_files=_as_string_tuple(
            meta.get('generated_projection_files', [])
        ),
        archive_roots=archive_roots,
        placeholder_names=_as_string_tuple(source_boundary.get('placeholder_names', [])),
        runtime_artifact_root_files=_as_string_tuple(runtime_artifacts.get('root_files', [])),
        runtime_artifact_root_dirs=_as_string_tuple(runtime_artifacts.get('root_dirs', [])),
        runtime_report_roots=_as_string_tuple(runtime_artifacts.get('report_roots', [])),
        runtime_cache_root=_require_nonempty_string(
            runtime_artifacts.get('cache_root'),
            field='docs.runtime_artifacts.cache_root',
        ),
        runtime_helper_output_by_residue=_parse_runtime_helper_outputs(
            generated_views.get('runtime_helper_outputs', [])
        ),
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
globals()['DOCS_POLICY'] = _build_docs_policy(_POLICY_PAYLOAD)
