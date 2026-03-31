"""Shared support helpers for governance-kernel planning and validation.

Responsibility: Provide shared loaders, payload coercion, and stage/scope helpers.
Usage: Import from governance-kernel support modules and wrappers.
Boundary: Reads tracked kernel files and returns normalized in-memory payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_STAGE_ORDER',
    'GOVERNANCE_KERNEL_EXCEPTIONS_PATH',
    'GOVERNANCE_KERNEL_PROFILE_PATH',
    'GOVERNANCE_KERNEL_SCHEMA_PATH',
    'load_governance_kernel_exceptions',
    'load_governance_kernel_profile',
    'load_governance_kernel_schema',
]

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_KERNEL_PROFILE_PATH = Path('system/profile.toml')
GOVERNANCE_KERNEL_SCHEMA_PATH = Path('system/kernel.schema.json')
GOVERNANCE_KERNEL_EXCEPTIONS_PATH = Path('system/exceptions.toml')

DEFAULT_STAGE_ORDER = (
    'scaffold',
    'edit',
    'commit',
    'push',
    'ci_fast',
    'ci_full',
    'scheduled',
)

# ============================================================================
# Public API
# ============================================================================


def load_governance_kernel_schema(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel JSON schema."""
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_SCHEMA_PATH)
    raw_payload = json.loads(read_text(path, encoding='utf-8'))
    if not isinstance(raw_payload, dict):
        raise TypeError('Governance kernel schema must be a JSON object.')
    return {str(key): value for key, value in raw_payload.items()}


def load_governance_kernel_profile(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel profile."""
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_PROFILE_PATH)
    return _load_toml_dict(path, label='Governance kernel profile')


def load_governance_kernel_exceptions(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel exception registry."""
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_EXCEPTIONS_PATH)
    return _load_toml_dict(path, label='Governance kernel exceptions')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_kernel_path(root: Optional[Path], rel_path: Path) -> Path:
    base = root or repo_root()
    return (base / rel_path).resolve()


def _load_bootstrap_payload(
    issues: List[str],
    label: str,
    loader: Callable[[Optional[Path]], Dict[str, object]],
    root: Optional[Path],
) -> Optional[Dict[str, object]]:
    try:
        return loader(root)
    except Exception as exc:  # noqa: BLE001 - bootstrap validation should aggregate issues
        issues.append(f'{label} failed: {exc}')
        return None


def _run_bootstrap_validation(
    label: str,
    validator: Callable[..., List[str]],
    *args,
) -> List[str]:
    try:
        return validator(*args)
    except Exception as exc:  # noqa: BLE001 - validation should aggregate issues
        return [f'{label} failed: {exc}']


def _load_toml_dict(path: Path, *, label: str) -> Dict[str, object]:
    content = read_text(path, encoding='utf-8-sig')
    raw_payload = tomllib.loads(content)
    if not isinstance(raw_payload, dict):
        raise TypeError(f'{label} must be a TOML table root.')
    return {str(key): value for key, value in raw_payload.items()}


def _mapping(value: object, *, label: str) -> Dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f'{label} must be a mapping.')
    return {str(key): item for key, item in value.items()}


def _table_sequence(value: object, *, label: str) -> Tuple[Dict[str, object], ...]:
    if not isinstance(value, list):
        raise TypeError(f'{label} must be a table-array list.')
    return tuple(_mapping(item, label=label) for item in value)


def _string_list(value: object) -> Tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    items = []
    for item in value:
        token = str(item or '').strip()
        if token:
            items.append(token)
    return tuple(items)


def _normalize_governance_path(value: object) -> str:
    text = str(value or '').strip()
    if not text:
        return ''
    normalized = normalize_rel_path(text)
    return '' if normalized == '.' else normalized


def _normalize_paths(paths: Sequence[object]) -> Tuple[str, ...]:
    ordered: List[str] = []
    seen = set()
    for raw in paths:
        token = _normalize_governance_path(raw)
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return tuple(ordered)


def _claims_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    claims = _mapping(profile.get('claims'), label='claims')
    return {
        str(key): _mapping(value, label='claim {0}'.format(key)) for key, value in claims.items()
    }


def _proof_sets_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    proof_sets = _mapping(profile.get('proof_sets'), label='proof_sets')
    return {
        str(key): _mapping(value, label='proof set {0}'.format(key))
        for key, value in proof_sets.items()
    }


def _projection_sets_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    projection_sets = _mapping(profile.get('projection_sets'), label='projection_sets')
    return {
        str(key): _mapping(value, label='projection set {0}'.format(key))
        for key, value in projection_sets.items()
    }


def _construction_sets_payload(profile: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    construction_sets = _mapping(profile.get('construction_sets', {}), label='construction_sets')
    return {
        str(key): _mapping(value, label='construction set {0}'.format(key))
        for key, value in construction_sets.items()
    }


def _meta_version(profile: Dict[str, object]) -> int:
    meta = _mapping(profile.get('meta'), label='meta')
    value = meta.get('version')
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError('meta.version must be an integer.')
    return value


def _stage_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    stages = _mapping(profile.get('stages'), label='stages')
    ordered = _string_list(stages.get('ordered'))
    return ordered or DEFAULT_STAGE_ORDER


def _require_stage(stage_order: Sequence[str], stage: str) -> str:
    token = str(stage or '').strip()
    if token not in stage_order:
        message = 'Unknown governance stage: {0}'.format(token or '<empty>')
        raise ValueError(message)
    return token


def _stage_leq(stage_order: Sequence[str], earliest: str, current: str) -> bool:
    return stage_order.index(str(earliest)) <= stage_order.index(str(current))


def _claim_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    claims = set(_claims_payload(profile))
    resolver = _mapping(profile.get('resolver'), label='resolver')
    ordered = [
        claim_id for claim_id in _string_list(resolver.get('path_order')) if claim_id in claims
    ]
    for claim_id in sorted(claims):
        if claim_id not in ordered:
            ordered.append(claim_id)
    return tuple(ordered)


def _ordered_unique_claim_ids(
    profile: Dict[str, object],
    resolutions: Sequence[Dict[str, object]],
) -> List[str]:
    touched = {
        str(item.get('claimId') or '').strip() for item in resolutions if item.get('claimId')
    }
    return [claim_id for claim_id in _claim_order(profile) if claim_id in touched]


def _proof_ids_in_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    stage_order = _stage_order(profile)
    proof_sets = _proof_sets_payload(profile)
    return tuple(
        proof_id
        for proof_id, _payload in sorted(
            proof_sets.items(),
            key=lambda item: (stage_order.index(str(item[1].get('earliest_stage'))), item[0]),
        )
    )


def _projection_ids_in_order(profile: Dict[str, object]) -> Tuple[str, ...]:
    return tuple(sorted(_projection_sets_payload(profile)))


def _selected_proof_ids(
    profile: Dict[str, object],
    paths: Sequence[str],
    claim_ids: Sequence[str],
    stage: str,
) -> List[str]:
    stage_order = _stage_order(profile)
    claims = _claims_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    attached = set()
    for claim_id in claim_ids:
        claim_payload = claims.get(claim_id, {})
        attached.update(_string_list(claim_payload.get('proof_sets')))
    selected = []
    for proof_id in _proof_ids_in_order(profile):
        proof_payload = proof_sets[proof_id]
        earliest = str(proof_payload.get('earliest_stage') or '')
        if earliest not in stage_order or not _stage_leq(stage_order, earliest, stage):
            continue
        scopes = _string_list(proof_payload.get('path_scopes'))
        if _paths_match_any_scope(paths, scopes) or (not scopes and proof_id in attached):
            selected.append(proof_id)
    return selected


def _selected_projection_ids(profile: Dict[str, object], claim_ids: Sequence[str]) -> List[str]:
    claims = _claims_payload(profile)
    projection_order = _projection_ids_in_order(profile)
    selected: List[str] = []
    seen = set()
    for claim_id in claim_ids:
        for projection_id in _string_list(claims.get(claim_id, {}).get('projection_sets')):
            if projection_id not in projection_order or projection_id in seen:
                continue
            seen.add(projection_id)
            selected.append(projection_id)
    return selected


def _selected_construction_ids(
    profile: Dict[str, object],
    claim_ids: Sequence[str],
    stage: str,
) -> List[str]:
    if stage != 'scaffold':
        return []
    claims = _claims_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    selected: List[str] = []
    seen = set()
    for claim_id in claim_ids:
        for construction_id in _string_list(claims.get(claim_id, {}).get('construction_sets')):
            if construction_id not in construction_sets or construction_id in seen:
                continue
            seen.add(construction_id)
            selected.append(construction_id)
    return selected


def _validate_exceptions_structure(
    profile: Dict[str, object],
    exceptions_payload: Dict[str, object],
    *,
    known_principle_ids: Sequence[str] = (),
) -> List[str]:
    issues: List[str] = []
    claims = _claims_payload(profile)
    principle_id_set = set(known_principle_ids)
    policy = _mapping(exceptions_payload.get('policy'), label='exceptions.policy')
    review = _mapping(exceptions_payload.get('review'), label='exceptions.review')
    stage_order = _stage_order(profile)
    for stage_name in _string_list(review.get('required_stages')):
        if stage_name not in stage_order:
            issues.append(
                'exceptions.review.required_stages contains unknown stage: {0}'.format(stage_name)
            )
    example = exceptions_payload.get('example_entry')
    if isinstance(example, dict):
        example_payload = _mapping(example, label='exceptions.example_entry')
        claim_id = str(example_payload.get('claim_id') or '').strip()
        required_stage = str(example_payload.get('required_stage') or '').strip()
        if claim_id and claim_id not in claims:
            issues.append(
                'exceptions.example_entry references unknown claim_id: {0}'.format(claim_id)
            )
        if required_stage and required_stage not in stage_order:
            issues.append(
                'exceptions.example_entry uses unknown required_stage: {0}'.format(required_stage)
            )
        for principle_id in _string_list(example_payload.get('principle_ids')):
            if principle_id_set and principle_id not in principle_id_set:
                issues.append(
                    'exceptions.example_entry references unknown principle_id: {0}'.format(
                        principle_id
                    )
                )
    if policy.get('single_registry') is not True:
        issues.append('exceptions.policy.single_registry must be true.')
    return issues


def _match_scope(path_value: str, scope: str) -> bool:
    pattern = _normalize_governance_path(scope)
    if pattern == '.':
        return True
    if pattern.endswith('/**'):
        prefix = pattern[:-3].rstrip('/')
        return path_value == prefix or path_value.startswith(prefix + '/')
    regex = []
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == '*':
            if index + 1 < len(pattern) and pattern[index + 1] == '*':
                regex.append('.*')
                index += 2
                continue
            regex.append('[^/]*')
            index += 1
            continue
        if char == '?':
            regex.append('[^/]')
            index += 1
            continue
        if char in '.^$+{}[]|()':
            regex.append('\\' + char)
        else:
            regex.append(char)
        index += 1
    return re.match('^' + ''.join(regex) + '$', path_value) is not None


def _paths_match_any_scope(paths: Sequence[str], scopes: Sequence[str]) -> bool:
    if not scopes:
        return False
    return any(any(_match_scope(path_value, scope) for scope in scopes) for path_value in paths)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
