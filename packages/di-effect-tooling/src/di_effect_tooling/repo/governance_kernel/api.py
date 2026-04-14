"""Governance kernel public facade.

Responsibility: expose the stable governance-kernel API and bootstrap orchestration helpers.
Usage: import from observe-mode runners and governance-kernel checks.
Boundary: facade and orchestration only; focused helpers live in concrete submodules.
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

from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.root import repo_root

from .coverage import _validate_principle_coverage
from .coverage import (
    validate_governance_principle_coverage as validate_governance_principle_coverage_impl,
)
from .graph import _validate_compiled_graph
from .graph import _validate_graph_surface
from .graph import compile_governance_graph as compile_governance_graph_source
from .pivots import GOVERNANCE_KERNEL_PIVOT_SCHEMA_PATH
from .pivots import GOVERNANCE_KERNEL_PIVOTS_PATH
from .pivots import load_governance_kernel_pivot_schema
from .pivots import load_governance_kernel_pivots
from .pivots import load_governance_kernel_profile
from .pivots import validate_governance_kernel_pivot_surface
from .registry import GOVERNANCE_PRINCIPLES_PATH
from .registry import GOVERNANCE_VOCABULARY_PATH
from .registry import _governed_claim_ids
from .registry import _governed_subject_ids
from .registry import _principles_payload
from .registry import _selected_principle_ids
from .registry import _validate_principle_registry_config
from .registry import _validate_principle_registry_structure
from .registry import load_governance_principles
from .registry import load_governance_vocabulary
from .registry import (
    validate_governance_principle_registry as validate_governance_principle_registry_impl,
)
from .support import DEFAULT_STAGE_ORDER
from .support import GOVERNANCE_KERNEL_EXCEPTIONS_PATH
from .support import GOVERNANCE_KERNEL_SCHEMA_PATH
from .support import _claim_ids_for_subject_ids
from .support import _claims_payload
from .support import _construction_sets_payload
from .support import _load_bootstrap_payload
from .support import _mapping
from .support import _meta_version
from .support import _normalize_paths
from .support import _ordered_unique_subject_ids
from .support import _paths_match_any_scope
from .support import _planned_transition_rows
from .support import _projection_sets_payload
from .support import _proof_sets_payload
from .support import _require_stage
from .support import _run_bootstrap_validation
from .support import _selected_construction_ids
from .support import _selected_projection_ids
from .support import _selected_proof_ids
from .support import _stage_order
from .support import _string_list
from .support import _subject_id_for_profile_claim_id
from .support import _subjects_payload
from .support import _utc_now
from .support import _validate_exceptions_structure
from .support import load_governance_kernel_exceptions
from .support import load_governance_kernel_schema

# ============================================================================
# Constants
# ============================================================================

_INSCRIPTION_LEDGER_PATH = Path('system/inscription_ledger.toml')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOVERNANCE_KERNEL_EXCEPTIONS_PATH',
    'GOVERNANCE_KERNEL_PIVOTS_PATH',
    'GOVERNANCE_KERNEL_PIVOT_SCHEMA_PATH',
    'GOVERNANCE_KERNEL_SCHEMA_PATH',
    'GOVERNANCE_PRINCIPLES_PATH',
    'GOVERNANCE_VOCABULARY_PATH',
    'compile_governance_graph',
    'compile_governance_plan',
    'normalize_governance_path',
    'resolve_governance_claim',
    'resolve_governance_subject',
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
    return normalize_repo_path(value)


def resolve_governance_subject(profile: Dict[str, object], path_value: object) -> Dict[str, object]:
    """Resolve one path to the canonical governance subject closure."""
    path_token = normalize_governance_path(path_value)
    subjects = _subjects_payload(profile)
    resolver = _mapping(profile.get('resolver'), label='resolver')
    default_subject = str(resolver.get('default_subject') or '').strip()
    ordered_subjects = list(_string_list(resolver.get('subject_path_order'))) or list(subjects)
    matches = []
    for subject_id, subject_payload in subjects.items():
        owner_globs = _string_list(subject_payload.get('owner_globs'))
        if _paths_match_any_scope((path_token,), owner_globs):
            matches.append(subject_id)
    if not matches:
        subject_id = default_subject
        claim_id = str(subjects.get(subject_id, {}).get('claim_id') or '').strip()
        return {
            'path': path_token,
            'subject_id': subject_id,
            'matched_subject_ids': [],
            'claim_id': claim_id,
            'matched_claim_ids': [],
            'resolution': 'default',
        }
    ordered_matches = [subject_id for subject_id in ordered_subjects if subject_id in matches]
    subject_id = ordered_matches[0] if ordered_matches else sorted(matches)[0]
    claim_id = str(subjects.get(subject_id, {}).get('claim_id') or '').strip()
    matched_subject_ids = list(ordered_matches) if ordered_matches else sorted(matches)
    matched_claim_ids = [
        str(subjects.get(matched_subject_id, {}).get('claim_id') or '').strip()
        for matched_subject_id in matched_subject_ids
        if str(subjects.get(matched_subject_id, {}).get('claim_id') or '').strip()
    ]
    resolution = 'matched'
    if not ordered_matches:
        resolution = 'fallback'
    elif len(matches) > 1 or matches[0] != subject_id:
        resolution = 'ordered'
    return {
        'path': path_token,
        'subject_id': subject_id,
        'matched_subject_ids': tuple(matched_subject_ids),
        'claim_id': claim_id,
        'matched_claim_ids': tuple(matched_claim_ids),
        'resolution': resolution,
    }


def resolve_governance_claim(profile: Dict[str, object], path_value: object) -> Dict[str, object]:
    """Resolve one path to the canonical governance claim."""
    return resolve_governance_subject(profile, path_value)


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
    resolutions = [resolve_governance_subject(profile, path) for path in normalized_paths]
    subject_ids = _ordered_unique_subject_ids(profile, resolutions)
    claim_ids = _claim_ids_for_subject_ids(profile, subject_ids)
    proof_ids = _selected_proof_ids(profile, normalized_paths, subject_ids, stage_name)
    projection_ids = _selected_projection_ids(profile, subject_ids)
    construction_ids = _selected_construction_ids(profile, subject_ids, stage_name)
    principle_payload = principles_payload or load_governance_principles(
        repo_root(),
        profile=profile,
    )
    principle_ids = _selected_principle_ids(profile, subject_ids, stage_name, principle_payload)
    claims = _claims_payload(profile)
    subjects = _subjects_payload(profile)
    principles = _principles_payload(principle_payload)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    subject_rows = []
    for subject_id in subject_ids:
        subject_payload = subjects[subject_id]
        claim_id = str(subject_payload.get('claim_id') or '').strip()
        subject_rows.append(
            {
                'id': subject_id,
                'claim_id': claim_id,
                'description': str(subject_payload.get('description') or ''),
                'earliest_stage': str(subject_payload.get('earliest_stage') or ''),
                'supports_changed_only': bool(subject_payload.get('supports_changed_only')),
                'proof_set_ids': list(_string_list(subject_payload.get('proof_sets'))),
                'projection_ids': list(_string_list(subject_payload.get('projection_sets'))),
                'construction_set_ids': list(
                    _string_list(subject_payload.get('construction_sets'))
                ),
            }
        )
    claim_rows = []
    for claim_id in claim_ids:
        claim_payload = claims[claim_id]
        claim_rows.append(
            {
                'id': claim_id,
                'subject_id': _subject_id_for_profile_claim_id(profile, claim_id),
                'description': str(claim_payload.get('description') or ''),
                'earliest_stage': str(claim_payload.get('earliest_stage') or ''),
                'supports_changed_only': bool(claim_payload.get('supports_changed_only')),
                'proof_set_ids': list(_string_list(claim_payload.get('proof_sets'))),
                'projection_ids': list(_string_list(claim_payload.get('projection_sets'))),
                'construction_set_ids': list(_string_list(claim_payload.get('construction_sets'))),
            }
        )
    principle_rows = []
    for principle_id in principle_ids:
        principle_entry = principles[principle_id]
        governed_claim_ids = _governed_claim_ids(profile, principle_entry)
        principle_rows.append(
            {
                'id': principle_id,
                'kind': str(principle_entry.get('kind') or ''),
                'owner': str(principle_entry.get('owner') or ''),
                'invariant': str(principle_entry.get('invariant') or ''),
                'earliest_stage': str(principle_entry.get('earliest_stage') or ''),
                'governed_claim_ids': governed_claim_ids,
                'governed_subject_ids': _governed_subject_ids(profile, principle_entry),
                'blocking_proof_set_ids': list(
                    _string_list(principle_entry.get('blocking_proof_sets'))
                ),
                'full_proof_set_ids': list(_string_list(principle_entry.get('full_proof_sets'))),
                'construction_set_ids': list(
                    _string_list(principle_entry.get('construction_sets'))
                ),
                'telemetry_keys': list(_string_list(principle_entry.get('telemetry_keys'))),
                'exception_policy': str(principle_entry.get('exception_policy') or ''),
                'tool_backends': list(_string_list(principle_entry.get('tool_backends'))),
            }
        )
    transition_rows = _planned_transition_rows(
        stage=stage_name,
        paths=normalized_paths,
        resolutions=resolutions,
        subject_ids=subject_ids,
        claim_ids=claim_ids,
        principle_ids=principle_ids,
        proof_ids=proof_ids,
        projection_ids=projection_ids,
        construction_ids=construction_ids,
    )
    return {
        'version': int(_meta_version(profile)),
        'mode': 'observe',
        'generated_at_utc': _utc_now(),
        'stage': stage_name,
        'paths': list(normalized_paths),
        'resolved_paths': resolutions,
        'transitions': transition_rows,
        'subjects': subject_rows,
        'claims': claim_rows,
        'principles': principle_rows,
        'proof_sets': [
            {
                'id': proof_id,
                'description': str(proof_sets[proof_id].get('description') or ''),
                'earliest_stage': str(proof_sets[proof_id].get('earliest_stage') or ''),
                'supports_changed_only': bool(proof_sets[proof_id].get('supports_changed_only')),
                'runtime_requirement': str(proof_sets[proof_id].get('runtime_requirement') or ''),
                'path_scopes': list(_string_list(proof_sets[proof_id].get('path_scopes'))),
                'commands': list(_string_list(proof_sets[proof_id].get('commands'))),
            }
            for proof_id in proof_ids
        ],
        'projections': [
            {
                'id': projection_id,
                'description': str(projection_sets[projection_id].get('description') or ''),
                'derive_commands': list(
                    _string_list(projection_sets[projection_id].get('derive_commands'))
                ),
                'drift_check_commands': list(
                    _string_list(projection_sets[projection_id].get('drift_check_commands'))
                ),
            }
            for projection_id in projection_ids
        ],
        'construction_sets': [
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
            'path_count': len(normalized_paths),
            'transition_count': len(transition_rows),
            'subject_count': len(subject_ids),
            'claim_count': len(claim_ids),
            'principle_count': len(principle_ids),
            'proof_set_count': len(proof_ids),
            'projection_count': len(projection_ids),
            'construction_set_count': len(construction_ids),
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
    pivot_schema = _load_bootstrap_payload(
        issues,
        'pivot schema load',
        load_governance_kernel_pivot_schema,
        root,
    )
    pivots_payload = _load_bootstrap_payload(
        issues,
        'kernel pivots load',
        load_governance_kernel_pivots,
        root,
    )
    profile = None
    if pivots_payload is not None:
        profile = _load_bootstrap_payload(
            issues,
            'kernel registry load',
            load_governance_kernel_profile,
            root,
        )
    exceptions_payload = _load_bootstrap_payload(
        issues,
        'kernel exceptions load',
        load_governance_kernel_exceptions,
        root,
    )
    if pivots_payload is not None and pivot_schema is not None:
        issues.extend(
            _run_bootstrap_validation(
                'pivot registry surface validation',
                validate_governance_kernel_pivot_surface,
                pivots_payload,
                pivot_schema,
            )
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
            'kernel registry structure validation',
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
    issues.extend(_validate_inscription_ledger_surface(root))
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


def _validate_inscription_ledger_surface(root: Path) -> List[str]:
    ledger_path = root / _INSCRIPTION_LEDGER_PATH
    try:
        payload = load_toml_mapping(ledger_path, encoding='utf-8')
    except Exception as exc:  # noqa: BLE001 - bootstrap validation should aggregate issues
        return [f'inscription ledger validation failed: {exc}']

    issues: List[str] = []
    raw_truth = payload.get('truth')
    if raw_truth is None:
        truth: Dict[str, object] = {}
    else:
        truth = _mapping(raw_truth, label='truth')
    canonical_source = str(truth.get('canonical_source') or '').strip()
    if not canonical_source:
        issues.append('inscription ledger validation failed: truth.canonical_source is required')

    inscriptions = payload.get('inscriptions')
    if not isinstance(inscriptions, list):
        return issues

    for index, inscription in enumerate(inscriptions):
        row = _mapping(inscription, label='inscription')
        proof_reference = str(row.get('proof_reference') or '').strip()
        if not proof_reference:
            continue
        proof_path = root / proof_reference
        if proof_path.exists():
            continue
        issues.append(
            'inscription ledger validation failed: '
            f'inscriptions[{index}].proof_reference does not exist: {proof_reference}'
        )
    return issues


def _validate_profile_structure(profile: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    claims = _claims_payload(profile)
    subjects = _subjects_payload(profile)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    construction_sets = _construction_sets_payload(profile)
    stage_order = _stage_order(profile)
    resolver = _mapping(profile.get('resolver'), label='resolver')
    issues.extend(_validate_principle_registry_config(profile))
    issues.extend(_validate_resolver_structure(subjects, resolver))
    issues.extend(_validate_stage_order_entries(stage_order))
    issues.extend(
        _validate_subject_payloads(
            subjects,
            claims=claims,
            proof_sets=proof_sets,
            projection_sets=projection_sets,
            construction_sets=construction_sets,
            stage_order=stage_order,
        )
    )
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
    subjects: Dict[str, Dict[str, object]],
    resolver: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    subject_ids = set(subjects)
    default_subject = str(resolver.get('default_subject') or '').strip()
    if not default_subject or default_subject not in subject_ids:
        issues.append('resolver.default_subject must reference an existing subject.')
    subject_path_order = _string_list(resolver.get('subject_path_order'))
    for subject_id in subject_path_order:
        if subject_id not in subject_ids:
            issues.append(f'resolver.subject_path_order references unknown subject: {subject_id}')
    if subject_path_order:
        missing_subjects = sorted(
            subject_id for subject_id in subject_ids if subject_id not in subject_path_order
        )
        for subject_id in missing_subjects:
            issues.append(f'resolver.subject_path_order omits subject: {subject_id}')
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
            _validate_surface_stage_and_owner('claim', claim_id, claim_payload, stage_order)
        )
        issues.extend(
            _validate_surface_reference_membership(
                'claim',
                claim_id,
                _string_list(claim_payload.get('proof_sets')),
                available=proof_sets,
                reference_label='proof set',
            )
        )
        issues.extend(
            _validate_surface_reference_membership(
                'claim',
                claim_id,
                _string_list(claim_payload.get('projection_sets')),
                available=projection_sets,
                reference_label='projection set',
            )
        )
        issues.extend(
            _validate_surface_reference_membership(
                'claim',
                claim_id,
                _string_list(claim_payload.get('construction_sets')),
                available=construction_sets,
                reference_label='construction set',
            )
        )
    return issues


def _validate_subject_payloads(
    subjects: Dict[str, Dict[str, object]],
    *,
    claims: Dict[str, Dict[str, object]],
    proof_sets: Dict[str, Dict[str, object]],
    projection_sets: Dict[str, Dict[str, object]],
    construction_sets: Dict[str, Dict[str, object]],
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    projected_claim_ids = set()
    for subject_id, subject_payload in subjects.items():
        issues.extend(
            _validate_surface_stage_and_owner('subject', subject_id, subject_payload, stage_order)
        )
        issues.extend(
            _validate_surface_reference_membership(
                'subject',
                subject_id,
                _string_list(subject_payload.get('proof_sets')),
                available=proof_sets,
                reference_label='proof set',
            )
        )
        issues.extend(
            _validate_surface_reference_membership(
                'subject',
                subject_id,
                _string_list(subject_payload.get('projection_sets')),
                available=projection_sets,
                reference_label='projection set',
            )
        )
        issues.extend(
            _validate_surface_reference_membership(
                'subject',
                subject_id,
                _string_list(subject_payload.get('construction_sets')),
                available=construction_sets,
                reference_label='construction set',
            )
        )
        claim_id = str(subject_payload.get('claim_id') or '').strip()
        if not claim_id:
            issues.append(f'subject {subject_id} must declare claim_id.')
            continue
        if claim_id not in claims:
            issues.append(f'subject {subject_id} references unknown claim: {claim_id}')
            continue
        if claim_id in projected_claim_ids:
            issues.append(f'subject {subject_id} duplicates projected claim: {claim_id}')
            continue
        projected_claim_ids.add(claim_id)
        issues.extend(
            _validate_subject_claim_projection(
                subject_id,
                subject_payload,
                claim_id,
                claims[claim_id],
            )
        )
    for claim_id in claims:
        if claim_id not in projected_claim_ids:
            issues.append(f'claim {claim_id} is missing subject projection.')
    return issues


def _validate_surface_stage_and_owner(
    surface_label: str,
    surface_id: str,
    surface_payload: Dict[str, object],
    stage_order: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    if not _string_list(surface_payload.get('owner_globs')):
        issues.append(f'{surface_label} {surface_id} must declare owner_globs.')
    earliest = str(surface_payload.get('earliest_stage') or '')
    if earliest not in stage_order:
        issues.append(f'{surface_label} {surface_id} uses unknown earliest_stage: {earliest}')
    return issues


def _validate_surface_reference_membership(
    surface_label: str,
    surface_id: str,
    references: Sequence[str],
    *,
    available: Dict[str, Dict[str, object]],
    reference_label: str,
) -> List[str]:
    return [
        f'{surface_label} {surface_id} references unknown {reference_label}: {reference_id}'
        for reference_id in references
        if reference_id not in available
    ]


def _validate_subject_claim_projection(
    subject_id: str,
    subject_payload: Dict[str, object],
    claim_id: str,
    claim_payload: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    comparable_fields = (
        (
            'description',
            str(subject_payload.get('description') or ''),
            str(claim_payload.get('description') or ''),
        ),
        (
            'owner_globs',
            list(_string_list(subject_payload.get('owner_globs'))),
            list(_string_list(claim_payload.get('owner_globs'))),
        ),
        (
            'proof_sets',
            list(_string_list(subject_payload.get('proof_sets'))),
            list(_string_list(claim_payload.get('proof_sets'))),
        ),
        (
            'projection_sets',
            list(_string_list(subject_payload.get('projection_sets'))),
            list(_string_list(claim_payload.get('projection_sets'))),
        ),
        (
            'construction_sets',
            list(_string_list(subject_payload.get('construction_sets'))),
            list(_string_list(claim_payload.get('construction_sets'))),
        ),
        (
            'earliest_stage',
            str(subject_payload.get('earliest_stage') or ''),
            str(claim_payload.get('earliest_stage') or ''),
        ),
        (
            'supports_changed_only',
            bool(subject_payload.get('supports_changed_only')),
            bool(claim_payload.get('supports_changed_only')),
        ),
        (
            'exception_policy',
            str(subject_payload.get('exception_policy') or ''),
            str(claim_payload.get('exception_policy') or ''),
        ),
    )
    for field_name, subject_value, claim_value in comparable_fields:
        if subject_value != claim_value:
            issues.append(
                'subject {0} diverges from claim {1} for {2}.'.format(
                    subject_id,
                    claim_id,
                    field_name,
                )
            )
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
