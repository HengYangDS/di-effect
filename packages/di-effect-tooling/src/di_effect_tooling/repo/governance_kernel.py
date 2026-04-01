"""Governance kernel loading, routing, and bootstrap validation helpers.

Responsibility: Compile governance plans and validate kernel bootstrap assets.
Usage: Import from observe-mode runners and bootstrap checks.
Boundary: Reads tracked kernel files and computes derived plan/graph payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root

from .governance_kernel_coverage import _validate_principle_coverage
from .governance_kernel_coverage import (
    validate_governance_principle_coverage as validate_governance_principle_coverage_impl,
)
from .governance_kernel_graph import _validate_compiled_graph
from .governance_kernel_graph import _validate_graph_surface
from .governance_kernel_graph import compile_governance_graph as compile_governance_graph_source
from .governance_kernel_registry import GOVERNANCE_PRINCIPLES_PATH
from .governance_kernel_registry import GOVERNANCE_VOCABULARY_PATH
from .governance_kernel_registry import _principles_payload
from .governance_kernel_registry import _selected_principle_ids
from .governance_kernel_registry import _validate_principle_registry_config
from .governance_kernel_registry import _validate_principle_registry_structure
from .governance_kernel_registry import load_governance_principles
from .governance_kernel_registry import load_governance_vocabulary
from .governance_kernel_registry import (
    validate_governance_principle_registry as validate_governance_principle_registry_impl,
)
from .governance_kernel_support import DEFAULT_STAGE_ORDER
from .governance_kernel_support import GOVERNANCE_KERNEL_EXCEPTIONS_PATH
from .governance_kernel_support import GOVERNANCE_KERNEL_PROFILE_PATH
from .governance_kernel_support import GOVERNANCE_KERNEL_SCHEMA_PATH
from .governance_kernel_support import _claims_payload
from .governance_kernel_support import _construction_sets_payload
from .governance_kernel_support import _load_bootstrap_payload
from .governance_kernel_support import _mapping
from .governance_kernel_support import _meta_version
from .governance_kernel_support import _normalize_paths
from .governance_kernel_support import _ordered_unique_claim_ids
from .governance_kernel_support import _paths_match_any_scope
from .governance_kernel_support import _projection_sets_payload
from .governance_kernel_support import _proof_sets_payload
from .governance_kernel_support import _require_stage
from .governance_kernel_support import _run_bootstrap_validation
from .governance_kernel_support import _selected_construction_ids
from .governance_kernel_support import _selected_projection_ids
from .governance_kernel_support import _selected_proof_ids
from .governance_kernel_support import _stage_order
from .governance_kernel_support import _string_list
from .governance_kernel_support import _utc_now
from .governance_kernel_support import _validate_exceptions_structure
from .governance_kernel_support import load_governance_kernel_exceptions
from .governance_kernel_support import load_governance_kernel_profile
from .governance_kernel_support import load_governance_kernel_schema

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOVERNANCE_KERNEL_EXCEPTIONS_PATH',
    'GOVERNANCE_KERNEL_PROFILE_PATH',
    'GOVERNANCE_KERNEL_SCHEMA_PATH',
    'GOVERNANCE_PRINCIPLES_PATH',
    'GOVERNANCE_VOCABULARY_PATH',
    'compile_governance_graph',
    'compile_governance_plan',
    'normalize_governance_path',
    'resolve_governance_claim',
    'validate_governance_kernel_bootstrap',
    'validate_governance_principle_coverage',
    'validate_governance_principle_registry',
]

# ============================================================================
# Types and Constants
# ============================================================================

_PYTHON_MODULE_MIN_TOKENS = 3
_PYTHON_MODULE_NAME_INDEX = 2

# ============================================================================
# Public API
# ============================================================================


def normalize_governance_path(value: object) -> str:
    """Normalize one candidate repo path to POSIX-relative form."""
    text = str(value or '').strip()
    if not text:
        return ''
    normalized = normalize_rel_path(text)
    return '' if normalized == '.' else normalized


def resolve_governance_claim(profile: Dict[str, object], path_value: object) -> Dict[str, object]:
    """Resolve one path to the canonical governance claim."""
    path_token = normalize_governance_path(path_value)
    claims = _claims_payload(profile)
    resolver = _mapping(profile.get('resolver'), label='resolver')
    default_claim = str(resolver.get('default_claim') or '').strip()
    ordered_claims = list(_string_list(resolver.get('path_order'))) or list(claims)
    matches = []
    for claim_id, claim_payload in claims.items():
        owner_globs = _string_list(claim_payload.get('owner_globs'))
        if _paths_match_any_scope((path_token,), owner_globs):
            matches.append(claim_id)
    if not matches:
        return {
            'path': path_token,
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
        'path': path_token,
        'claimId': claim_id,
        'matchedClaimIds': tuple(matches),
        'resolution': resolution,
    }


def compile_governance_plan(
    profile: Dict[str, object],
    paths: Sequence[object],
    *,
    stage: str,
    principles_payload: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Compile one observe-mode governance plan."""
    stage_name = _require_stage(_stage_order(profile), stage)
    normalized_paths = _normalize_paths(paths)
    resolutions = [resolve_governance_claim(profile, path) for path in normalized_paths]
    claim_ids = _ordered_unique_claim_ids(profile, resolutions)
    proof_ids = _selected_proof_ids(profile, normalized_paths, claim_ids, stage_name)
    projection_ids = _selected_projection_ids(profile, claim_ids)
    construction_ids = _selected_construction_ids(profile, claim_ids, stage_name)
    principle_payload = principles_payload or load_governance_principles(
        repo_root(),
        profile=profile,
    )
    principle_ids = _selected_principle_ids(profile, claim_ids, stage_name, principle_payload)
    claims = _claims_payload(profile)
    principles = _principles_payload(principle_payload)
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
        'principles': [
            {
                'id': principle_id,
                'kind': str(principles[principle_id].get('kind') or ''),
                'owner': str(principles[principle_id].get('owner') or ''),
                'invariant': str(principles[principle_id].get('invariant') or ''),
                'earliestStage': str(principles[principle_id].get('earliest_stage') or ''),
                'governedClaimIds': list(
                    _string_list(principles[principle_id].get('governed_claims'))
                ),
                'blockingProofSetIds': list(
                    _string_list(principles[principle_id].get('blocking_proof_sets'))
                ),
                'fullProofSetIds': list(
                    _string_list(principles[principle_id].get('full_proof_sets'))
                ),
                'constructionSetIds': list(
                    _string_list(principles[principle_id].get('construction_sets'))
                ),
                'telemetryKeys': list(_string_list(principles[principle_id].get('telemetry_keys'))),
                'exceptionPolicy': str(principles[principle_id].get('exception_policy') or ''),
                'toolBackends': list(_string_list(principles[principle_id].get('tool_backends'))),
            }
            for principle_id in principle_ids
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
            'principleCount': len(principle_ids),
            'proofSetCount': len(proof_ids),
            'projectionCount': len(projection_ids),
            'constructionSetCount': len(construction_ids),
        },
    }


def compile_governance_graph(
    profile: Dict[str, object],
    exceptions_payload: Optional[Dict[str, object]] = None,
    principles_payload: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Compile the kernel graph payload from tracked profile data."""
    return compile_governance_graph_source(
        profile,
        exceptions_payload,
        principles_payload=principles_payload,
        load_governance_principles_fn=load_governance_principles,
    )


def validate_governance_kernel_bootstrap(root: Optional[Path] = None) -> List[str]:
    """Validate kernel bootstrap files, references, and graph compilation."""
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
    principles_payload = _load_bootstrap_payload(
        issues,
        'principle registry load',
        lambda resolved_root: load_governance_principles(resolved_root, profile=profile),
        root,
    )
    vocabulary_payload = _load_bootstrap_payload(
        issues,
        'vocabulary registry load',
        lambda resolved_root: load_governance_vocabulary(resolved_root, profile=profile),
        root,
    )
    issues.extend(
        _collect_bootstrap_validation_issues(
            profile,
            schema=schema,
            exceptions_payload=exceptions_payload,
            principles_payload=principles_payload,
            vocabulary_payload=vocabulary_payload,
            root=root or repo_root(),
        )
    )
    return issues


def validate_governance_principle_registry(root: Optional[Path] = None) -> List[str]:
    """Validate principle and vocabulary registry structure."""
    return validate_governance_principle_registry_impl(
        root,
        load_governance_kernel_profile_fn=load_governance_kernel_profile,
        load_governance_principles_fn=load_governance_principles,
        load_governance_vocabulary_fn=load_governance_vocabulary,
    )


def validate_governance_principle_coverage(root: Optional[Path] = None) -> List[str]:
    """Validate principle coverage closure across claims, proofs, and exceptions."""
    return validate_governance_principle_coverage_impl(
        root,
        load_governance_kernel_profile_fn=load_governance_kernel_profile,
        load_governance_kernel_exceptions_fn=load_governance_kernel_exceptions,
        load_governance_principles_fn=load_governance_principles,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_bootstrap_validation_issues(
    profile: Dict[str, object],
    *,
    schema: Optional[Dict[str, object]],
    exceptions_payload: Optional[Dict[str, object]],
    principles_payload: Optional[Dict[str, object]],
    vocabulary_payload: Optional[Dict[str, object]],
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
    if principles_payload is not None and vocabulary_payload is not None:
        issues.extend(
            _run_bootstrap_validation(
                'principle registry validation',
                _validate_principle_registry_structure,
                profile,
                principles_payload,
                vocabulary_payload,
            )
        )
        issues.extend(
            _run_bootstrap_validation(
                'principle coverage validation',
                _validate_principle_coverage,
                profile,
                principles_payload,
                exceptions_payload or {},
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
        known_principle_ids = set(_principles_payload(principles_payload or {}).keys())
        issues.extend(
            _run_bootstrap_validation(
                'kernel exceptions validation',
                lambda current_profile, current_exceptions: _validate_exceptions_structure(
                    current_profile,
                    current_exceptions,
                    known_principle_ids=known_principle_ids,
                ),
                profile,
                exceptions_payload,
            )
        )
    graph = _load_bootstrap_graph(issues, profile, exceptions_payload, principles_payload)
    if graph is None:
        return issues
    issues.extend(_validate_compiled_graph(graph))
    if schema is not None:
        issues.extend(_validate_graph_surface(schema, graph))
    return issues


def _load_bootstrap_graph(
    issues: List[str],
    profile: Dict[str, object],
    exceptions_payload: Optional[Dict[str, object]],
    principles_payload: Optional[Dict[str, object]],
) -> Optional[Dict[str, object]]:
    try:
        return compile_governance_graph(
            profile,
            exceptions_payload,
            principles_payload=principles_payload,
        )
    except Exception as exc:  # noqa: BLE001 - bootstrap validation should aggregate issues
        issues.append(f'kernel graph compilation failed: {exc}')
        return None


def _validate_profile_structure(profile: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    claims = _claims_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    stage_order = _stage_order(profile)
    resolver = _mapping(profile.get('resolver'), label='resolver')
    issues.extend(_validate_principle_registry_config(profile))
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
        issues.extend(_validate_claim_stage_and_owner(claim_id, claim_payload, stage_order))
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
    return [
        f'claim {claim_id} references unknown {reference_label}: {reference_id}'
        for reference_id in references
        if reference_id not in available
    ]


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
            issues.extend(_validate_command_target(command, root, label=f'proof set {proof_id}'))
    for projection_id, projection_payload in _projection_sets_payload(profile).items():
        for command in _string_list(projection_payload.get('derive_commands')):
            issues.extend(
                _validate_command_target(
                    command,
                    root,
                    label=f'projection set {projection_id} derive',
                )
            )
        for command in _string_list(projection_payload.get('drift_check_commands')):
            issues.extend(
                _validate_command_target(
                    command,
                    root,
                    label=f'projection set {projection_id} drift',
                )
            )
    return issues


def _validate_command_target(command: str, root: Path, *, label: str) -> List[str]:
    module = _command_module_name(command)
    if module is None:
        return []
    if _resolve_module_path(root, module) is not None:
        return []
    return [f'{label} targets missing module: {module}']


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
