"""Graph compilation helpers for the governance kernel.

Responsibility: Compile and validate the derived governance graph payload.
Usage: Import from governance-kernel bootstrap validation and reporting code.
Boundary: Build derived graph structures from loaded payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import cast

from di_effect_tooling.repo.root import repo_root

from .governance_kernel_registry import _principle_ids_in_order
from .governance_kernel_registry import _principles_payload
from .governance_kernel_registry import load_governance_principles
from .governance_kernel_support import _claim_order
from .governance_kernel_support import _claims_payload
from .governance_kernel_support import _mapping
from .governance_kernel_support import _meta_version
from .governance_kernel_support import _projection_ids_in_order
from .governance_kernel_support import _projection_sets_payload
from .governance_kernel_support import _proof_ids_in_order
from .governance_kernel_support import _proof_sets_payload
from .governance_kernel_support import _string_list
from .governance_kernel_support import _utc_now

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compile_governance_graph',
]

# ============================================================================
# Types and Constants
# ============================================================================

_REQUIRED_GRAPH_FIELDS = (
    'version',
    'generatedAtUtc',
    'claims',
    'principles',
    'proofSets',
    'projections',
    'relationships',
)

# ============================================================================
# Public API
# ============================================================================


def compile_governance_graph(
    profile: Dict[str, object],
    exceptions_payload: Optional[Dict[str, object]] = None,
    principles_payload: Optional[Dict[str, object]] = None,
    *,
    load_governance_principles_fn: Callable[..., Dict[str, object]] = load_governance_principles,
) -> Dict[str, object]:
    """Compile the kernel graph payload from tracked profile data."""
    claims = _claims_payload(profile)
    principle_payload = principles_payload or load_governance_principles_fn(
        repo_root(),
        profile=profile,
    )
    principles = _principles_payload(principle_payload)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    relationships: List[Dict[str, str]] = []
    graph_claims = _compile_graph_claims(profile, claims, relationships)
    graph_principles = _compile_graph_principles(principle_payload, principles, relationships)
    graph_proofs = _compile_graph_proofs(profile, proof_sets)
    graph_projections = _compile_graph_projections(profile, projection_sets)
    graph_exceptions = _active_exception_entries(exceptions_payload or {})
    for exception_entry in graph_exceptions:
        for principle_id in _string_list(exception_entry.get('principleIds')):
            relationships.append(
                {'from': str(exception_entry.get('id') or ''), 'type': 'waives', 'to': principle_id}
            )
    return {
        'version': int(_meta_version(profile)),
        'generatedAtUtc': _utc_now(),
        'claims': graph_claims,
        'principles': graph_principles,
        'proofSets': graph_proofs,
        'projections': graph_projections,
        'exceptions': graph_exceptions,
        'relationships': relationships,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _compile_graph_claims(
    profile: Dict[str, object],
    claims: Dict[str, Dict[str, object]],
    relationships: List[Dict[str, str]],
) -> List[Dict[str, object]]:
    graph_claims = []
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
    return graph_claims


def _compile_graph_principles(
    principles_payload: Dict[str, object],
    principles: Dict[str, Dict[str, object]],
    relationships: List[Dict[str, str]],
) -> List[Dict[str, object]]:
    graph_principles = []
    for principle_id in _principle_ids_in_order(principles_payload):
        principle_entry = principles[principle_id]
        blocking_proofs = list(_string_list(principle_entry.get('blocking_proof_sets')))
        full_proofs = list(_string_list(principle_entry.get('full_proof_sets')))
        governed_claim_ids = list(_string_list(principle_entry.get('governed_claims')))
        graph_principles.append(
            {
                'id': principle_id,
                'kind': str(principle_entry.get('kind') or ''),
                'owner': str(principle_entry.get('owner') or ''),
                'invariant': str(principle_entry.get('invariant') or ''),
                'truthRefs': list(_string_list(principle_entry.get('truth_refs'))),
                'earliestStage': str(principle_entry.get('earliest_stage') or ''),
                'governedClaimIds': governed_claim_ids,
                'blockingProofSetIds': blocking_proofs,
                'fullProofSetIds': full_proofs,
                'constructionSetIds': list(_string_list(principle_entry.get('construction_sets'))),
                'telemetryKeys': list(_string_list(principle_entry.get('telemetry_keys'))),
                'exceptionPolicy': str(principle_entry.get('exception_policy') or ''),
                'toolBackends': list(_string_list(principle_entry.get('tool_backends'))),
            }
        )
        for claim_id in governed_claim_ids:
            relationships.append({'from': principle_id, 'type': 'governs', 'to': claim_id})
        for proof_id in blocking_proofs:
            relationships.append({'from': principle_id, 'type': 'blocked_by', 'to': proof_id})
        for proof_id in full_proofs:
            relationships.append({'from': principle_id, 'type': 'validated_by', 'to': proof_id})
    return graph_principles


def _compile_graph_proofs(
    profile: Dict[str, object],
    proof_sets: Dict[str, Dict[str, object]],
) -> List[Dict[str, object]]:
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
    return graph_proofs


def _compile_graph_projections(
    profile: Dict[str, object],
    projection_sets: Dict[str, Dict[str, object]],
) -> List[Dict[str, object]]:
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
    return graph_projections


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
                    'principleIds': list(_string_list(item_payload.get('principle_ids'))),
                    'toolBackendIds': list(_string_list(item_payload.get('tool_backend_ids'))),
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
    for key in ('claims', 'principles', 'proofSets', 'projections', 'exceptions'):
        raw_items = graph.get(key, [])
        if not isinstance(raw_items, list):
            issues.append(f'compiled graph field {key} must be a list.')
            continue
        for item in raw_items:
            if not isinstance(item, dict):
                issues.append(f'compiled graph field {key} contains a non-object entry.')
                continue
            item_id = str(_mapping(item, label='compiled graph node').get('id') or '').strip()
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
            issues.append(f'compiled graph relationship references unknown source: {source}')
        if target and target not in node_ids:
            issues.append(f'compiled graph relationship references unknown target: {target}')
    return issues


def _validate_graph_surface(
    schema: Dict[str, object],
    graph: Dict[str, object],
) -> List[str]:
    issues: List[str] = []
    expected = _string_list(schema.get('required')) or _REQUIRED_GRAPH_FIELDS
    for field in expected:
        if field not in graph:
            issues.append(f'compiled graph missing required field: {field}')
    if not isinstance(graph.get('version'), int):
        issues.append('compiled graph version must be an integer.')
    if not str(graph.get('generatedAtUtc') or '').strip():
        issues.append('compiled graph generatedAtUtc must be non-empty.')
    return issues
