"""Skill-activation payload resolution and manifest runtime.

Responsibility: resolve activation payloads and read or write the canonical activation manifest.
Usage: import from guidance checks, governance-facts composition, or other activation consumers.
Boundary: contract projection and manifest I/O only; scope authority and reporting stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.numbers import positive_int_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import ManifestBindingSpec
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import load_bound_manifest_payload
from di_effect_tooling.repo.runtime.artifacts.manifest_binding import (
    materialize_bound_manifest_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    resolve_active_skill_manifest_path,
)
from di_effect_tooling.repo.runtime.skill_activation.policy.obligations import (
    collect_activation_obligations,
)

from .contracts import POLICY_PATH
from .contracts import collect_contract_issues
from .contracts import load_contract_payload
from .scope import activation_scope_paths
from .scope import match_skill_names
from .scope import normalize_paths

# ============================================================================
# Types and Constants
# ============================================================================

SKILL_ACTIVATION_SCHEMA_VERSION = 1
_ACTIVATION_LIST_FIELDS = (
    'intent_tokens',
    'pre_reads',
    'during_rules',
    'post_checks',
    'broadcast_targets',
    'closure_artifacts',
    'may_coactivate',
    'supports',
    'excludes',
)
_ACTIVATION_LIST_FIELD_SPECS = projection_fields(
    _ACTIVATION_LIST_FIELDS,
    normalizer=lambda value: list(value) if isinstance(value, (list, tuple)) else [],
    default=(),
)
_CONTRACT_ACTIVATION_SKILL_FIELDS = (
    projection_field('name', normalizer=text_token, default=''),
    projection_field('priority', normalizer=positive_int_token, default=1),
    projection_field('subject', normalizer=text_token, default=''),
    projection_field('operation', normalizer=text_token, default=''),
    projection_field('authority', normalizer=text_token, default=''),
    projection_field('lifecycle', normalizer=text_token, default=''),
    projection_field(
        'matched_paths',
        normalizer=lambda value: list(value) if isinstance(value, (list, tuple)) else [],
        default=(),
    ),
    *_ACTIVATION_LIST_FIELD_SPECS,
)
_POLICY_META_FIELDS = (
    projection_field(
        'version',
        normalizer=lambda value: value if isinstance(value, int) else 0,
        default=0,
    ),
    projection_field('owner', normalizer=text_token, default=''),
    projection_field('updated', normalizer=text_token, default=''),
)

# ============================================================================
# Public API
# ============================================================================


def resolve_activation_payload(root: Path, *, paths: Sequence[object]) -> dict[str, object]:
    """Resolve the canonical activation payload for one repo-relative path set."""
    contract = load_contract_payload(root)
    normalized_paths = activation_scope_paths(paths)
    raw_rows = contract.get('skills')
    rows = raw_rows if isinstance(raw_rows, tuple) else ()
    matched_paths: set[str] = set()
    skills: list[dict[str, object]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        skill_row = _string_key_mapping(row)
        skill_name = text_token(skill_row.get('name'))
        if not skill_name:
            continue
        current_matches = tuple(
            path for path in normalized_paths if skill_name in match_skill_names((skill_row,), path)
        )
        if not current_matches:
            continue
        skills.append(_contract_activation_skill_row(skill_row, matched_paths=current_matches))
        matched_paths.update(current_matches)
    unmatched_paths = [path for path in normalized_paths if path not in matched_paths]
    return _build_activation_payload(
        policy_path=text_token(contract.get('policy_path')) or POLICY_PATH.as_posix(),
        policy_meta=contract.get('meta'),
        normalized_paths=normalized_paths,
        skills=skills,
        matched_paths=tuple(matched_paths),
        unmatched_paths=unmatched_paths,
    )


def materialize_activation_manifest(
    root: Path,
    *,
    paths: Sequence[object],
    output_path: str | Path,
) -> tuple[dict[str, object], str]:
    """Resolve and persist one canonical activation payload for the provided scope."""
    normalized_paths = activation_scope_paths(paths)
    issues = collect_contract_issues(root, paths=normalized_paths)
    if issues:
        raise ValueError('\n'.join(issues))
    payload = resolve_activation_payload(root, paths=normalized_paths)
    return materialize_bound_manifest_payload(
        root,
        spec=_activation_manifest_spec(),
        payload=payload,
        output_path=output_path,
    )


def load_activation_payload(
    root: Path,
    *,
    manifest_path: str | Path | None = None,
    env: Mapping[str, str] | None = None,
) -> dict[str, object] | None:
    """Load one optional activation payload from manifest path or env."""
    return load_bound_manifest_payload(
        root,
        spec=_activation_manifest_spec(),
        manifest_path=manifest_path,
        env=env,
    )


def normalize_activation_payload(raw_payload: Mapping[str, object]) -> dict[str, object]:
    """Normalize one activation payload mapping and rebuild summary fields."""
    schema_version = raw_payload.get('schema_version')
    if schema_version != SKILL_ACTIVATION_SCHEMA_VERSION:
        raise ValueError('unsupported schema_version')
    policy_meta_raw = raw_payload.get('policy_meta', {})
    if policy_meta_raw and not isinstance(policy_meta_raw, Mapping):
        raise TypeError('policy_meta must be a mapping')
    normalized_paths = normalize_paths(_path_values(raw_payload.get('paths')))
    skills_raw = raw_payload.get('skills', [])
    if not isinstance(skills_raw, list):
        raise TypeError('skills must be a list')
    skills: list[dict[str, object]] = []
    matched_paths: set[str] = set()
    for index, raw_skill in enumerate(skills_raw):
        if not isinstance(raw_skill, Mapping):
            raise TypeError(f'skills[{index}] must be a mapping')
        skill_row = _normalized_activation_skill_row(_string_key_mapping(raw_skill), index=index)
        matched_paths.update(str(path) for path in _path_values(skill_row.get('matched_paths')))
        skills.append(skill_row)
    unmatched = normalize_paths(_path_values(raw_payload.get('unmatched_paths')))
    return _build_activation_payload(
        policy_path=text_token(raw_payload.get('policy_path')) or POLICY_PATH.as_posix(),
        policy_meta=policy_meta_raw,
        normalized_paths=normalized_paths,
        skills=skills,
        matched_paths=tuple(matched_paths),
        unmatched_paths=unmatched,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _activation_manifest_spec() -> ManifestBindingSpec:
    return ManifestBindingSpec(
        resolve_default_path=_default_activation_manifest_path,
        normalize_payload=normalize_activation_payload,
    )


def _default_activation_manifest_path(
    root: Path,
    env: Mapping[str, str] | None,
) -> Path | None:
    return resolve_active_skill_manifest_path(root, env=env, require_file=False)


def _contract_activation_skill_row(
    row: Mapping[str, object],
    *,
    matched_paths: Sequence[str],
) -> dict[str, object]:
    return project_mapping(
        {
            **dict(row),
            'matched_paths': matched_paths,
        },
        _CONTRACT_ACTIVATION_SKILL_FIELDS,
    )


def _normalized_activation_skill_row(
    raw_skill: Mapping[str, object],
    *,
    index: int,
) -> dict[str, object]:
    name = text_token(raw_skill.get('name'))
    if not name:
        raise ValueError(f'skills[{index}].name must be non-empty')
    priority = raw_skill.get('priority')
    if not isinstance(priority, int) or priority <= 0:
        raise ValueError(f'skills[{index}].priority must be a positive integer')
    matched = normalize_paths(_path_values(raw_skill.get('matched_paths')))
    skill_row: dict[str, object] = {
        'name': name,
        'priority': priority,
        'subject': text_token(raw_skill.get('subject')),
        'operation': text_token(raw_skill.get('operation')),
        'authority': text_token(raw_skill.get('authority')),
        'lifecycle': text_token(raw_skill.get('lifecycle')),
        'matched_paths': list(matched),
    }
    for field in _ACTIVATION_LIST_FIELDS:
        value = raw_skill.get(field)
        if field in {'may_coactivate', 'supports', 'excludes'} and value in (None, (), []):
            skill_row[field] = []
            continue
        skill_row[field] = list(
            _require_payload_string_list(value, field=f'skills[{index}].{field}')
        )
    return skill_row


def _path_values(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _string_key_mapping(raw: object) -> dict[str, object]:
    if not isinstance(raw, Mapping):
        raise TypeError('activation payload item must be a mapping')
    normalized: dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError('activation payload mapping keys must be strings')
        normalized[key] = value
    return normalized


def _require_payload_string_list(value: object, *, field: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError(f'{field} must be a list[str]')
    items = normalize_str_sequence((str(raw) for raw in value), field=field)
    if not items:
        raise ValueError(f'{field} must be non-empty')
    return items


def _normalized_policy_meta(meta_raw: object) -> dict[str, object]:
    return project_mapping(mapping_payload(meta_raw), _POLICY_META_FIELDS)


def _build_activation_payload(
    *,
    policy_path: str,
    policy_meta: object,
    normalized_paths: Sequence[object],
    skills: Sequence[Mapping[str, object]],
    matched_paths: Sequence[object],
    unmatched_paths: Sequence[object],
) -> dict[str, object]:
    sorted_skills = sorted(
        skills,
        key=lambda row: (
            non_negative_int_token(row.get('priority')),
            text_token(row.get('name')),
        ),
    )
    obligations = collect_activation_obligations({'skills': sorted_skills})
    normalized_path_rows = normalize_paths(normalized_paths)
    normalized_unmatched_paths = normalize_paths(unmatched_paths)
    normalized_matched_paths = normalize_paths(matched_paths)
    payload: dict[str, object] = {
        'schema_version': SKILL_ACTIVATION_SCHEMA_VERSION,
        'policy_path': normalize_repo_path(text_token(policy_path) or POLICY_PATH.as_posix())
        or POLICY_PATH.as_posix(),
        'policy_meta': _normalized_policy_meta(policy_meta),
        'paths': list(normalized_path_rows),
        'skills': [dict(row) for row in sorted_skills],
        'obligations': obligations,
        'unmatched_paths': list(normalized_unmatched_paths),
        'summary': {
            'path_count': len(normalized_path_rows),
            'skill_count': len(sorted_skills),
            'matched_path_count': len(normalized_matched_paths),
            'unmatched_path_count': len(normalized_unmatched_paths),
            'pre_read_count': len(obligations['pre_reads']),
            'during_rule_count': len(obligations['during_rules']),
            'post_check_count': len(obligations['post_checks']),
            'broadcast_target_count': len(obligations['broadcast_targets']),
            'closure_artifact_count': len(obligations['closure_artifacts']),
        },
    }
    return payload
