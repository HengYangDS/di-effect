"""Governance kernel loading, routing, and bootstrap validation helpers.

Responsibility: Compile governance plans and validate kernel bootstrap assets.
Usage: Import from observe-mode runners and bootstrap checks.
Boundary: Reads tracked kernel files and computes derived plan/graph payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import shlex
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.packages import package_src_paths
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
    'compile_governance_graph',
    'compile_governance_plan',
    'load_governance_kernel_exceptions',
    'load_governance_kernel_profile',
    'load_governance_kernel_schema',
    'normalize_governance_path',
    'resolve_governance_claim',
    'validate_governance_kernel_bootstrap',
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

_REQUIRED_GRAPH_FIELDS = (
    'version',
    'generatedAtUtc',
    'claims',
    'proofSets',
    'projections',
    'relationships',
)

_PYTHON_MODULE_MIN_TOKENS = 3
_PYTHON_MODULE_NAME_INDEX = 2

# ============================================================================
# Public API
# ============================================================================


def load_governance_kernel_schema(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel JSON schema.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: Parsed schema payload.

    Raises:
        TypeError: Raised when the schema file does not decode to a JSON object.
    """
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_SCHEMA_PATH)
    raw_payload = json.loads(read_text(path, encoding='utf-8'))
    if not isinstance(raw_payload, dict):
        raise TypeError('Governance kernel schema must be a JSON object.')
    return {str(key): value for key, value in raw_payload.items()}


def load_governance_kernel_profile(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel profile.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: Parsed profile payload.
    """
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_PROFILE_PATH)
    return _load_toml_dict(path, label='Governance kernel profile')


def load_governance_kernel_exceptions(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the governance kernel exception registry.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: Parsed exceptions payload.
    """
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_EXCEPTIONS_PATH)
    return _load_toml_dict(path, label='Governance kernel exceptions')


def normalize_governance_path(value: object) -> str:
    """Normalize one candidate repo path to POSIX-relative form.

    Args:
        value (object): Candidate path-like value.

    Returns:
        str: Normalized relative path token.
    """
    token = normalize_rel_path(str(value or ''))
    token = token.lstrip('/')
    return token or '.'


def resolve_governance_claim(profile: Dict[str, object], rel_path: object) -> Dict[str, object]:
    """Resolve one path to its primary governance claim.

    Args:
        profile (Dict[str, object]): Loaded kernel profile payload.
        rel_path (object): Repo-relative path token.

    Returns:
        Dict[str, object]: Resolution payload for the path.
    """
    claims = _claims_payload(profile)
    resolver = _mapping(profile.get('resolver'), label='resolver')
    default_claim = str(resolver.get('default_claim') or '').strip()
    ordered_claims = _claim_order(profile)
    path_value = normalize_governance_path(rel_path)
    matches: List[str] = []
    for claim_id, claim_payload in claims.items():
        owner_globs = _string_list(claim_payload.get('owner_globs'))
        if any(_match_scope(path_value, scope) for scope in owner_globs):
            matches.append(claim_id)
    if not matches:
        return {
            'path': path_value,
            'claimId': default_claim,
            'matchedClaimIds': [],
            'resolution': 'default',
        }
    ordered_matches = [claim_id for claim_id in ordered_claims if claim_id in matches]
    claim_id = ordered_matches[0] if ordered_matches else sorted(matches)[0]
    resolution = 'matched'
    if not ordered_matches:
        resolution = 'fallback'
    elif len(matches) > 1 or matches[0] != claim_id:
        resolution = 'ordered'
    return {
        'path': path_value,
        'claimId': claim_id,
        'matchedClaimIds': tuple(matches),
        'resolution': resolution,
    }


def compile_governance_plan(
    profile: Dict[str, object],
    paths: Sequence[object],
    *,
    stage: str,
) -> Dict[str, object]:
    """Compile one observe-mode governance plan.

    Args:
        profile (Dict[str, object]): Loaded kernel profile payload.
        paths (Sequence[object]): Repo-relative changed paths.
        stage (str): Requested governance stage.

    Returns:
        Dict[str, object]: Deterministic observe-mode plan payload.
    """
    stage_order = _stage_order(profile)
    stage_name = _require_stage(stage_order, stage)
    normalized_paths = _normalize_paths(paths)
    resolutions = [resolve_governance_claim(profile, path) for path in normalized_paths]
    claim_ids = _ordered_unique_claim_ids(profile, resolutions)
    proof_ids = _selected_proof_ids(profile, normalized_paths, claim_ids, stage_name)
    projection_ids = _selected_projection_ids(profile, claim_ids)
    construction_ids = _selected_construction_ids(profile, claim_ids, stage_name)
    claims = _claims_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    return {
        'version': int(_meta_version(profile)),
        'mode': 'observe',
        'generatedAtUtc': _utc_now(),
        'stage': stage_name,
        'paths': list(normalized_paths),
        'resolvedPaths': resolutions,
        'claims': [
            {
                'id': claim_id,
                'description': str(claims[claim_id].get('description') or ''),
                'earliestStage': str(claims[claim_id].get('earliest_stage') or ''),
                'supportsChangedOnly': bool(claims[claim_id].get('supports_changed_only')),
                'proofSetIds': list(_string_list(claims[claim_id].get('proof_sets'))),
                'projectionIds': list(_string_list(claims[claim_id].get('projection_sets'))),
                'constructionSetIds': list(_string_list(claims[claim_id].get('construction_sets'))),
            }
            for claim_id in claim_ids
        ],
        'proofSets': [
            {
                'id': proof_id,
                'description': str(proof_sets[proof_id].get('description') or ''),
                'earliestStage': str(proof_sets[proof_id].get('earliest_stage') or ''),
                'supportsChangedOnly': bool(proof_sets[proof_id].get('supports_changed_only')),
                'runtimeRequirement': str(proof_sets[proof_id].get('runtime_requirement') or ''),
                'pathScopes': list(_string_list(proof_sets[proof_id].get('path_scopes'))),
                'commands': list(_string_list(proof_sets[proof_id].get('commands'))),
            }
            for proof_id in proof_ids
        ],
        'projections': [
            {
                'id': projection_id,
                'description': str(projection_sets[projection_id].get('description') or ''),
                'deriveCommands': list(
                    _string_list(projection_sets[projection_id].get('derive_commands'))
                ),
                'driftCheckCommands': list(
                    _string_list(projection_sets[projection_id].get('drift_check_commands'))
                ),
            }
            for projection_id in projection_ids
        ],
        'constructionSets': [
            {
                'id': construction_id,
                'description': str(construction_sets[construction_id].get('description') or ''),
                'entrypoints': list(
                    _string_list(construction_sets[construction_id].get('entrypoints'))
                ),
                'requiredOutputs': list(
                    _string_list(construction_sets[construction_id].get('required_outputs'))
                ),
            }
            for construction_id in construction_ids
        ],
        'summary': {
            'pathCount': len(normalized_paths),
            'claimCount': len(claim_ids),
            'proofSetCount': len(proof_ids),
            'projectionCount': len(projection_ids),
            'constructionSetCount': len(construction_ids),
        },
    }


def compile_governance_graph(
    profile: Dict[str, object],
    exceptions_payload: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Compile the kernel graph payload from tracked profile data.

    Args:
        profile (Dict[str, object]): Loaded kernel profile payload.
        exceptions_payload (Optional[Dict[str, object]]): Loaded exceptions payload.

    Returns:
        Dict[str, object]: Graph payload matching the tracked schema surface.
    """
    claims = _claims_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    graph_claims = []
    relationships = []
    for claim_id in _claim_order(profile):
        claim_payload = claims.get(claim_id)
        if claim_payload is None:
            continue
        proof_ids = list(_string_list(claim_payload.get('proof_sets')))
        projection_ids = list(_string_list(claim_payload.get('projection_sets')))
        graph_claims.append(
            {
                'id': claim_id,
                'description': str(claim_payload.get('description') or ''),
                'ownerSurfaces': list(_string_list(claim_payload.get('owner_globs'))),
                'proofSetIds': proof_ids,
                'projectionIds': projection_ids,
                'constructionSetIds': list(_string_list(claim_payload.get('construction_sets'))),
                'earliestStage': str(claim_payload.get('earliest_stage') or ''),
                'supportsChangedOnly': bool(claim_payload.get('supports_changed_only')),
                'exceptionPolicy': str(claim_payload.get('exception_policy') or ''),
            }
        )
        for proof_id in proof_ids:
            relationships.append({'from': claim_id, 'type': 'proves', 'to': proof_id})
        for projection_id in projection_ids:
            relationships.append({'from': claim_id, 'type': 'derives', 'to': projection_id})
    graph_proofs = []
    for proof_id in _proof_ids_in_order(profile):
        proof_payload = proof_sets[proof_id]
        graph_proofs.append(
            {
                'id': proof_id,
                'description': str(proof_payload.get('description') or ''),
                'earliestStage': str(proof_payload.get('earliest_stage') or ''),
                'supportsChangedOnly': bool(proof_payload.get('supports_changed_only')),
                'runtimeRequirement': str(proof_payload.get('runtime_requirement') or ''),
                'commands': list(_string_list(proof_payload.get('commands'))),
                'pathScopes': list(_string_list(proof_payload.get('path_scopes'))),
            }
        )
    graph_projections = []
    for projection_id in _projection_ids_in_order(profile):
        projection_payload = projection_sets[projection_id]
        graph_projections.append(
            {
                'id': projection_id,
                'description': str(projection_payload.get('description') or ''),
                'deriveCommands': list(_string_list(projection_payload.get('derive_commands'))),
                'driftCheckCommands': list(
                    _string_list(projection_payload.get('drift_check_commands'))
                ),
            }
        )
    return {
        'version': int(_meta_version(profile)),
        'generatedAtUtc': _utc_now(),
        'claims': graph_claims,
        'proofSets': graph_proofs,
        'projections': graph_projections,
        'exceptions': _active_exception_entries(exceptions_payload or {}),
        'relationships': relationships,
    }


def validate_governance_kernel_bootstrap(root: Optional[Path] = None) -> List[str]:
    """Validate kernel bootstrap files, references, and graph compilation.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        List[str]: Human-facing issue list. Empty when the bootstrap is valid.
    """
    issues: List[str] = []
    schema = _load_bootstrap_payload(
        issues, 'kernel schema load', load_governance_kernel_schema, root
    )
    profile = _load_bootstrap_payload(
        issues,
        'kernel profile load',
        load_governance_kernel_profile,
        root,
    )
    exceptions_payload = _load_bootstrap_payload(
        issues,
        'kernel exceptions load',
        load_governance_kernel_exceptions,
        root,
    )
    if profile is None:
        return issues
    issues.extend(
        _collect_bootstrap_validation_issues(
            profile,
            schema=schema,
            exceptions_payload=exceptions_payload,
            root=root or repo_root(),
        )
    )
    return issues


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


def _collect_bootstrap_validation_issues(
    profile: Dict[str, object],
    *,
    schema: Optional[Dict[str, object]],
    exceptions_payload: Optional[Dict[str, object]],
    root: Path,
) -> List[str]:
    issues: List[str] = []
    issues.extend(
        _run_bootstrap_validation(
            'kernel profile structure validation',
            _validate_profile_structure,
            profile,
        )
    )
    issues.extend(
        _run_bootstrap_validation(
            'kernel command target validation',
            _validate_profile_command_targets,
            profile,
            root,
        )
    )
    if exceptions_payload is not None:
        issues.extend(
            _run_bootstrap_validation(
                'kernel exceptions validation',
                _validate_exceptions_structure,
                profile,
                exceptions_payload,
            )
        )
    graph = _load_bootstrap_graph(issues, profile, exceptions_payload)
    if graph is None:
        return issues
    issues.extend(_validate_compiled_graph(graph))
    if schema is not None:
        issues.extend(_validate_graph_surface(schema, graph))
    return issues


def _run_bootstrap_validation(
    label: str,
    validator: Callable[..., List[str]],
    *args,
) -> List[str]:
    try:
        return validator(*args)
    except Exception as exc:  # noqa: BLE001 - bootstrap validation should aggregate issues
        return [f'{label} failed: {exc}']


def _load_bootstrap_graph(
    issues: List[str],
    profile: Dict[str, object],
    exceptions_payload: Optional[Dict[str, object]],
) -> Optional[Dict[str, object]]:
    try:
        return compile_governance_graph(profile, exceptions_payload)
    except Exception as exc:  # noqa: BLE001 - bootstrap validation should aggregate issues
        issues.append(f'kernel graph compilation failed: {exc}')
        return None


def _load_toml_dict(path: Path, *, label: str) -> Dict[str, object]:
    content = read_text(path, encoding='utf-8-sig')
    raw_payload = tomllib.loads(content)
    if not isinstance(raw_payload, dict):
        message = f'{label} must be a TOML table root.'
        raise TypeError(message)
    return {str(key): value for key, value in raw_payload.items()}


def _mapping(value: object, *, label: str) -> Dict[str, object]:
    if not isinstance(value, dict):
        message = f'{label} must be a mapping.'
        raise TypeError(message)
    return {str(key): item for key, item in value.items()}


def _string_list(value: object) -> Tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    items = []
    for item in value:
        token = str(item or '').strip()
        if token:
            items.append(token)
    return tuple(items)


def _normalize_paths(paths: Sequence[object]) -> Tuple[str, ...]:
    ordered: List[str] = []
    seen = set()
    for raw in paths:
        token = normalize_governance_path(raw)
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
    ordered = []
    for claim_id in _claim_order(profile):
        if claim_id in touched:
            ordered.append(claim_id)
    return ordered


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


def _match_scope(path_value: str, scope: str) -> bool:
    pattern = normalize_governance_path(scope)
    if pattern == '.':
        return True
    if pattern.endswith('/**'):
        prefix = pattern[:-3].rstrip('/')
        return path_value == prefix or path_value.startswith(prefix + '/')
    regex = []
    index = 0
    length = len(pattern)
    while index < length:
        char = pattern[index]
        if char == '*':
            if index + 1 < length and pattern[index + 1] == '*':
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
    import re

    return re.match('^' + ''.join(regex) + '$', path_value) is not None


def _paths_match_any_scope(paths: Sequence[str], scopes: Sequence[str]) -> bool:
    if not scopes:
        return False
    return any(any(_match_scope(path_value, scope) for scope in scopes) for path_value in paths)


def _validate_profile_structure(profile: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    claims = _claims_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    stage_order = _stage_order(profile)
    resolver = _mapping(profile.get('resolver'), label='resolver')
    issues.extend(_validate_resolver_structure(claims, resolver))
    issues.extend(_validate_stage_order_entries(stage_order))
    issues.extend(
        _validate_claim_payloads(
            claims,
            proof_sets=proof_sets,
            projection_sets=projection_sets,
            construction_sets=construction_sets,
            stage_order=stage_order,
        )
    )
    issues.extend(_validate_proof_payloads(proof_sets, stage_order))
    issues.extend(_validate_projection_payloads(projection_sets))
    issues.extend(_validate_compiler_payload(profile))
    return issues


def _validate_resolver_structure(
    claims: Dict[str, Dict[str, object]],
    resolver: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    default_claim = str(resolver.get('default_claim') or '').strip()
    if not default_claim or default_claim not in claims:
        issues.append('resolver.default_claim must reference an existing claim.')
    path_order = _string_list(resolver.get('path_order'))
    for claim_id in path_order:
        if claim_id not in claims:
            issues.append(f'resolver.path_order references unknown claim: {claim_id}')
    missing_in_order = sorted(claim_id for claim_id in claims if claim_id not in path_order)
    for claim_id in missing_in_order:
        issues.append(f'resolver.path_order omits claim: {claim_id}')
    return issues


def _validate_stage_order_entries(stage_order: Sequence[str]) -> List[str]:
    issues: List[str] = []
    if len(stage_order) != len(set(stage_order)):
        issues.append('stages.ordered must not contain duplicates.')
    for stage_name in stage_order:
        if stage_name not in DEFAULT_STAGE_ORDER:
            issues.append(f'stages.ordered contains unknown stage: {stage_name}')
    return issues


def _validate_claim_payloads(
    claims: Dict[str, Dict[str, object]],
    *,
    proof_sets: Dict[str, Dict[str, object]],
    projection_sets: Dict[str, Dict[str, object]],
    construction_sets: Dict[str, Dict[str, object]],
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for claim_id, claim_payload in claims.items():
        issues.extend(
            _validate_claim_stage_and_owner(
                claim_id,
                claim_payload,
                stage_order=stage_order,
            )
        )
        issues.extend(
            _validate_claim_reference_membership(
                claim_id,
                _string_list(claim_payload.get('proof_sets')),
                available=proof_sets,
                reference_label='proof set',
            )
        )
        issues.extend(
            _validate_claim_reference_membership(
                claim_id,
                _string_list(claim_payload.get('projection_sets')),
                available=projection_sets,
                reference_label='projection set',
            )
        )
        issues.extend(
            _validate_claim_reference_membership(
                claim_id,
                _string_list(claim_payload.get('construction_sets')),
                available=construction_sets,
                reference_label='construction set',
            )
        )
    return issues


def _validate_claim_stage_and_owner(
    claim_id: str,
    claim_payload: Dict[str, object],
    *,
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    if not _string_list(claim_payload.get('owner_globs')):
        issues.append(f'claim {claim_id} must declare owner_globs.')
    earliest = str(claim_payload.get('earliest_stage') or '')
    if earliest not in stage_order:
        issues.append(f'claim {claim_id} uses unknown earliest_stage: {earliest}')
    return issues


def _validate_claim_reference_membership(
    claim_id: str,
    references: Sequence[str],
    *,
    available: Dict[str, Dict[str, object]],
    reference_label: str,
) -> List[str]:
    issues: List[str] = []
    for reference_id in references:
        if reference_id not in available:
            issues.append(f'claim {claim_id} references unknown {reference_label}: {reference_id}')
    return issues


def _validate_proof_payloads(
    proof_sets: Dict[str, Dict[str, object]],
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for proof_id, proof_payload in proof_sets.items():
        earliest = str(proof_payload.get('earliest_stage') or '')
        if earliest not in stage_order:
            issues.append(f'proof set {proof_id} uses unknown earliest_stage: {earliest}')
        if not _string_list(proof_payload.get('commands')):
            issues.append(f'proof set {proof_id} must declare commands.')
    return issues


def _validate_projection_payloads(projection_sets: Dict[str, Dict[str, object]]) -> List[str]:
    issues: List[str] = []
    for projection_id, projection_payload in projection_sets.items():
        if not _string_list(projection_payload.get('derive_commands')):
            issues.append(f'projection set {projection_id} must declare derive_commands.')
        if not _string_list(projection_payload.get('drift_check_commands')):
            issues.append(f'projection set {projection_id} must declare drift_check_commands.')
    return issues


def _validate_compiler_payload(profile: Dict[str, object]) -> List[str]:
    compiler = _mapping(profile.get('compiler'), label='compiler')
    if str(compiler.get('entrypoint') or '').strip():
        return []
    return ['compiler.entrypoint must be non-empty.']


def _validate_profile_command_targets(profile: Dict[str, object], root: Path) -> List[str]:
    issues: List[str] = []
    compiler = _mapping(profile.get('compiler'), label='compiler')
    compiler_target = str(compiler.get('entrypoint') or '').strip()
    if compiler_target:
        issues.extend(_validate_command_target(compiler_target, root, label='compiler.entrypoint'))
    for proof_id, proof_payload in _proof_sets_payload(profile).items():
        for command in _string_list(proof_payload.get('commands')):
            issues.extend(
                _validate_command_target(command, root, label='proof set {0}'.format(proof_id))
            )
    for projection_id, projection_payload in _projection_sets_payload(profile).items():
        for command in _string_list(projection_payload.get('derive_commands')):
            issues.extend(
                _validate_command_target(
                    command,
                    root,
                    label='projection set {0} derive'.format(projection_id),
                )
            )
        for command in _string_list(projection_payload.get('drift_check_commands')):
            issues.extend(
                _validate_command_target(
                    command,
                    root,
                    label='projection set {0} drift'.format(projection_id),
                )
            )
    return issues


def _validate_command_target(command: str, root: Path, *, label: str) -> List[str]:
    module = _command_module_name(command)
    if module is None:
        return []
    target = _resolve_module_path(root, module)
    if target is None:
        return ['{0} targets missing module: {1}'.format(label, module)]
    return []


def _command_module_name(command: str) -> Optional[str]:
    raw = str(command or '').strip()
    if not raw or raw.startswith(('future:', '/')):
        return None
    try:
        tokens = shlex.split(raw)
    except ValueError:
        return None
    if len(tokens) >= _PYTHON_MODULE_MIN_TOKENS and tokens[1] == '-m':
        return tokens[_PYTHON_MODULE_NAME_INDEX]
    return None


def _resolve_module_path(root: Path, module: str) -> Optional[Path]:
    rel = Path(*str(module).split('.'))
    direct = (root / rel).with_suffix('.py')
    if direct.exists():
        return direct
    direct_main = root / rel / '__main__.py'
    if direct_main.exists():
        return direct_main
    for src in package_src_paths(root):
        candidate = src / rel.with_suffix('.py')
        if candidate.exists():
            return candidate
        candidate_main = src / rel / '__main__.py'
        if candidate_main.exists():
            return candidate_main
    return None


def _validate_exceptions_structure(
    profile: Dict[str, object],
    exceptions_payload: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    claims = _claims_payload(profile)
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
    if policy.get('single_registry') is not True:
        issues.append('exceptions.policy.single_registry must be true.')
    return issues


def _active_exception_entries(payload: Dict[str, object]) -> List[Dict[str, object]]:
    entries: List[Dict[str, object]] = []
    raw_entries = payload.get('entries')
    if isinstance(raw_entries, list):
        for item in raw_entries:
            if not isinstance(item, dict):
                continue
            item_payload = _mapping(item, label='exceptions.entries')
            if item_payload.get('active') is not True:
                continue
            entries.append(
                {
                    'id': str(item_payload.get('id') or ''),
                    'claimId': str(
                        item_payload.get('claim_id') or item_payload.get('claimId') or ''
                    ),
                    'owner': str(item_payload.get('owner') or ''),
                    'reason': str(item_payload.get('reason') or ''),
                    'expiresAt': str(
                        item_payload.get('expires_utc') or item_payload.get('expiresAt') or ''
                    ),
                    'active': True,
                }
            )
    return entries


def _validate_compiled_graph(graph: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    node_ids = _collect_graph_node_ids(graph, issues)
    relationships = graph.get('relationships')
    if not isinstance(relationships, list):
        issues.append('compiled graph field relationships must be a list.')
        return issues
    issues.extend(_validate_graph_relationships(cast(List[object], relationships), node_ids))
    return issues


def _collect_graph_node_ids(graph: Dict[str, object], issues: List[str]) -> Set[str]:
    node_ids: Set[str] = set()
    for key in ('claims', 'proofSets', 'projections', 'exceptions'):
        raw_items = graph.get(key, [])
        if not isinstance(raw_items, list):
            issues.append(f'compiled graph field {key} must be a list.')
            continue
        for item in raw_items:
            if not isinstance(item, dict):
                issues.append(f'compiled graph field {key} contains a non-object entry.')
                continue
            item_payload = _mapping(item, label='compiled graph node')
            item_id = str(item_payload.get('id') or '').strip()
            if item_id:
                node_ids.add(item_id)
    return node_ids


def _validate_graph_relationships(
    relationships: List[object],
    node_ids: Set[str],
) -> List[str]:
    issues: List[str] = []
    for relationship in relationships:
        if not isinstance(relationship, dict):
            issues.append('compiled graph contains a non-object relationship.')
            continue
        relationship_payload = _mapping(relationship, label='compiled graph relationship')
        source = str(relationship_payload.get('from') or '').strip()
        target = str(relationship_payload.get('to') or '').strip()
        if source and source not in node_ids:
            issues.append(
                'compiled graph relationship references unknown source: {0}'.format(source)
            )
        if target and target not in node_ids:
            issues.append(
                'compiled graph relationship references unknown target: {0}'.format(target)
            )
    return issues


def _validate_graph_surface(
    schema: Dict[str, object],
    graph: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    required = schema.get('required')
    required_fields = _string_list(required)
    expected = required_fields or _REQUIRED_GRAPH_FIELDS
    for field in expected:
        if field not in graph:
            issues.append('compiled graph missing required field: {0}'.format(field))
    if not isinstance(graph.get('version'), int):
        issues.append('compiled graph version must be an integer.')
    if not str(graph.get('generatedAtUtc') or '').strip():
        issues.append('compiled graph generatedAtUtc must be non-empty.')
    return issues


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
