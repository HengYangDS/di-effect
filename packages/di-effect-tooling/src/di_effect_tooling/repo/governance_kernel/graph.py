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

from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_tooling.repo.root import repo_root

from .registry import _governed_claim_ids
from .registry import _governed_subject_ids
from .registry import _principle_ids_in_order
from .registry import _principles_payload
from .registry import _selected_principle_ids
from .registry import load_governance_principles
from .support import _claim_order
from .support import _claims_payload
from .support import _exception_claim_id
from .support import _exception_subject_id
from .support import _mapping
from .support import _meta_version
from .support import _planned_transition_rows
from .support import _projection_ids_in_order
from .support import _projection_sets_payload
from .support import _proof_ids_in_order
from .support import _proof_sets_payload
from .support import _selected_construction_ids
from .support import _selected_projection_ids
from .support import _selected_proof_ids
from .support import _stage_leq
from .support import _stage_order
from .support import _string_list
from .support import _subject_id_for_profile_claim_id
from .support import _subject_order
from .support import _subjects_payload
from .support import _utc_now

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
    'generated_at_utc',
    'subjects',
    'transitions',
    'claims',
    'principles',
    'proof_sets',
    'projections',
    'relationships',
)
_GRAPH_SECTION_KINDS = {
    'subjects': 'subject',
    'transitions': 'transition',
    'claims': 'claim',
    'principles': 'principle',
    'proof_sets': 'proof_set',
    'projections': 'projection',
    'exceptions': 'exception',
}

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
    subjects = _subjects_payload(profile)
    principle_payload = principles_payload or load_governance_principles_fn(
        repo_root(),
        profile=profile,
    )
    principles = _principles_payload(principle_payload)
    proof_sets = _proof_sets_payload(profile)
    projection_sets = _projection_sets_payload(profile)
    graph_subjects = _compile_graph_subjects(profile, subjects)
    graph_transitions = _compile_graph_transitions(
        profile,
        subjects,
        principle_payload,
    )
    graph_claims = _compile_graph_claims(profile, claims)
    graph_principles = _compile_graph_principles(
        profile,
        principle_payload,
        principles,
    )
    graph_proofs = _compile_graph_proofs(profile, proof_sets)
    graph_projections = _compile_graph_projections(profile, projection_sets)
    graph_exceptions = _active_exception_entries(profile, exceptions_payload or {})
    graph_kernel = _compile_graph_kernel(
        graph_subjects=graph_subjects,
        graph_transitions=graph_transitions,
        graph_claims=graph_claims,
        graph_principles=graph_principles,
        graph_proofs=graph_proofs,
        graph_projections=graph_projections,
        graph_exceptions=graph_exceptions,
    )
    return {
        'version': int(_meta_version(profile)),
        'generated_at_utc': _utc_now(),
        'subjects': graph_subjects,
        'transitions': graph_transitions,
        'claims': graph_claims,
        'principles': graph_principles,
        'proof_sets': graph_proofs,
        'projections': graph_projections,
        'exceptions': graph_exceptions,
        'relationships': [edge.to_mapping() for edge in graph_kernel.edges()],
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _compile_graph_subjects(
    profile: Dict[str, object],
    subjects: Dict[str, Dict[str, object]],
) -> List[Dict[str, object]]:
    graph_subjects = []
    for subject_id in _subject_order(profile):
        subject_payload = subjects.get(subject_id)
        if subject_payload is None:
            continue
        claim_id = str(subject_payload.get('claim_id') or '').strip()
        proof_ids = list(_string_list(subject_payload.get('proof_sets')))
        projection_ids = list(_string_list(subject_payload.get('projection_sets')))
        graph_subjects.append(
            {
                'id': subject_id,
                'claim_id': claim_id,
                'description': str(subject_payload.get('description') or ''),
                'owner_surfaces': list(_string_list(subject_payload.get('owner_globs'))),
                'proof_set_ids': proof_ids,
                'projection_ids': projection_ids,
                'construction_set_ids': list(
                    _string_list(subject_payload.get('construction_sets'))
                ),
                'earliest_stage': str(subject_payload.get('earliest_stage') or ''),
                'supports_changed_only': bool(subject_payload.get('supports_changed_only')),
                'exception_policy': str(subject_payload.get('exception_policy') or ''),
            }
        )
    return graph_subjects


def _compile_graph_claims(
    profile: Dict[str, object],
    claims: Dict[str, Dict[str, object]],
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
                'subject_id': _subject_id_for_profile_claim_id(profile, claim_id),
                'description': str(claim_payload.get('description') or ''),
                'owner_surfaces': list(_string_list(claim_payload.get('owner_globs'))),
                'proof_set_ids': proof_ids,
                'projection_ids': projection_ids,
                'construction_set_ids': list(_string_list(claim_payload.get('construction_sets'))),
                'earliest_stage': str(claim_payload.get('earliest_stage') or ''),
                'supports_changed_only': bool(claim_payload.get('supports_changed_only')),
                'exception_policy': str(claim_payload.get('exception_policy') or ''),
            }
        )
    return graph_claims


def _compile_graph_transitions(
    profile: Dict[str, object],
    subjects: Dict[str, Dict[str, object]],
    principles_payload: Dict[str, object],
) -> List[Dict[str, object]]:
    graph_transitions = []
    for subject_id in _subject_order(profile):
        subject_payload = subjects.get(subject_id)
        if subject_payload is None:
            continue
        subject_transition_rows = _graph_transition_rows_for_subject(
            profile,
            subject_id,
            subject_payload,
            principles_payload=principles_payload,
        )
        graph_transitions.extend(subject_transition_rows)
    return graph_transitions


def _graph_transition_rows_for_subject(
    profile: Dict[str, object],
    subject_id: str,
    subject_payload: Dict[str, object],
    *,
    principles_payload: Dict[str, object],
) -> List[Dict[str, object]]:
    owner_surfaces = list(_string_list(subject_payload.get('owner_globs')))
    stage_order = _stage_order(profile)
    earliest_stage = str(subject_payload.get('earliest_stage') or '').strip()
    if earliest_stage not in stage_order:
        return []
    claim_id = str(subject_payload.get('claim_id') or '').strip()
    rows = []
    for stage in stage_order:
        if not _stage_leq(stage_order, earliest_stage, stage):
            continue
        transition_row = _graph_transition_row(
            profile,
            stage=stage,
            subject_id=subject_id,
            claim_id=claim_id,
            owner_surfaces=owner_surfaces,
            principles_payload=principles_payload,
        )
        if transition_row:
            rows.append(transition_row)
    return rows


def _graph_transition_row(
    profile: Dict[str, object],
    *,
    stage: str,
    subject_id: str,
    claim_id: str,
    owner_surfaces: List[str],
    principles_payload: Dict[str, object],
) -> Optional[Dict[str, object]]:
    proof_ids = _selected_proof_ids(profile, owner_surfaces, (subject_id,), stage)
    projection_ids = _selected_projection_ids(profile, (subject_id,))
    construction_ids = _selected_construction_ids(profile, (subject_id,), stage)
    principle_ids = _selected_principle_ids(
        profile,
        (subject_id,),
        stage,
        principles_payload,
    )
    transition_rows = _planned_transition_rows(
        stage=stage,
        paths=owner_surfaces,
        resolutions=(
            {
                'resolution': 'matched',
                'subject_id': subject_id,
                'claim_id': claim_id,
            },
        ),
        subject_ids=(subject_id,),
        claim_ids=(claim_id,) if claim_id else (),
        principle_ids=principle_ids,
        proof_ids=proof_ids,
        projection_ids=projection_ids,
        construction_ids=construction_ids,
    )
    if not transition_rows:
        return None
    transition_row = dict(transition_rows[0])
    transition_row.pop('inscription_refs', None)
    transition_row['owner_surfaces'] = owner_surfaces
    return transition_row


def _compile_graph_kernel(
    *,
    graph_subjects: List[Dict[str, object]],
    graph_transitions: List[Dict[str, object]],
    graph_claims: List[Dict[str, object]],
    graph_principles: List[Dict[str, object]],
    graph_proofs: List[Dict[str, object]],
    graph_projections: List[Dict[str, object]],
    graph_exceptions: List[Dict[str, object]],
) -> GraphKernel:
    return (
        GraphKernel()
        .with_nodes(_graph_nodes('subject', graph_subjects))
        .with_nodes(_graph_nodes('transition', graph_transitions))
        .with_nodes(_graph_nodes('claim', graph_claims))
        .with_nodes(_graph_nodes('principle', graph_principles))
        .with_nodes(_graph_nodes('proof_set', graph_proofs))
        .with_nodes(_graph_nodes('projection', graph_projections))
        .with_nodes(_graph_nodes('exception', graph_exceptions))
        .with_edges(_subject_projection_edges(graph_subjects))
        .with_edges(_claim_edges(graph_claims))
        .with_edges(_transition_row_edges(graph_transitions))
        .with_edges(_principle_edges(graph_principles))
        .with_edges(_exception_edges(graph_exceptions))
    )


def _graph_nodes(
    kind: str,
    rows: List[Dict[str, object]],
) -> List[GraphNode]:
    nodes = []
    for row in rows:
        node_id = str(row.get('id') or '').strip()
        if not node_id:
            continue
        nodes.append(GraphNode(node_id=node_id, kind=kind))
    return nodes


def _subject_projection_edges(
    graph_subjects: List[Dict[str, object]],
) -> List[GraphEdge]:
    edges = []
    for subject_row in graph_subjects:
        subject_id = str(subject_row.get('id') or '').strip()
        claim_id = str(subject_row.get('claim_id') or '').strip()
        if claim_id and subject_id and subject_id != claim_id:
            edges.append(
                GraphEdge(
                    source=subject_id,
                    relation_type='projects_to',
                    target=claim_id,
                )
            )
    return edges


def _claim_edges(
    graph_claims: List[Dict[str, object]],
) -> List[GraphEdge]:
    edges = []
    for claim_row in graph_claims:
        claim_id = str(claim_row.get('id') or '').strip()
        for proof_id in _string_list(claim_row.get('proof_set_ids')):
            edges.append(GraphEdge(source=claim_id, relation_type='proves', target=proof_id))
        for projection_id in _string_list(claim_row.get('projection_ids')):
            edges.append(
                GraphEdge(
                    source=claim_id,
                    relation_type='derives',
                    target=projection_id,
                )
            )
    return edges


def _transition_row_edges(
    graph_transitions: List[Dict[str, object]],
) -> List[GraphEdge]:
    edges = []
    for transition_row in graph_transitions:
        edges.extend(_transition_edges(transition_row))
    return edges


def _principle_edges(
    graph_principles: List[Dict[str, object]],
) -> List[GraphEdge]:
    edges = []
    for principle_row in graph_principles:
        principle_id = str(principle_row.get('id') or '').strip()
        for claim_id in _string_list(principle_row.get('governed_claim_ids')):
            edges.append(GraphEdge(source=principle_id, relation_type='governs', target=claim_id))
        for subject_id in _string_list(principle_row.get('governed_subject_ids')):
<<<<<<< HEAD
            edges.append(
                GraphEdge(source=principle_id, relation_type='governs', target=subject_id)
            )
        for proof_id in _string_list(principle_row.get('blocking_proof_set_ids')):
            edges.append(
                GraphEdge(source=principle_id, relation_type='blocked_by', target=proof_id)
            )
        for proof_id in _string_list(principle_row.get('full_proof_set_ids')):
            edges.append(
                GraphEdge(source=principle_id, relation_type='validated_by', target=proof_id)
            )
    return edges


def _exception_edges(
    graph_exceptions: List[Dict[str, object]],
) -> List[GraphEdge]:
    edges = []
    for exception_row in graph_exceptions:
        exception_id = str(exception_row.get('id') or '').strip()
        for principle_id in _string_list(exception_row.get('principle_ids')):
            edges.append(GraphEdge(source=exception_id, relation_type='waives', target=principle_id))
    return edges


def _transition_edges(
    transition_row: Dict[str, object],
) -> List[GraphEdge]:
    transition_id = str(transition_row.get('id') or '').strip()
    if not transition_id:
        return []
    edges = []
    for subject_id in _string_list(transition_row.get('subject_ids')):
        edges.append(GraphEdge(source=subject_id, relation_type='routes_to', target=transition_id))
    for claim_id in _string_list(transition_row.get('claim_ids')):
        edges.append(GraphEdge(source=claim_id, relation_type='routes_to', target=transition_id))
    for principle_id in _string_list(transition_row.get('principle_ids')):
        edges.append(GraphEdge(source=principle_id, relation_type='guards', target=transition_id))
    for proof_id in _string_list(transition_row.get('proof_set_ids')):
        edges.append(GraphEdge(source=transition_id, relation_type='proves', target=proof_id))
    for projection_id in _string_list(transition_row.get('projection_ids')):
        edges.append(
            GraphEdge(source=transition_id, relation_type='derives', target=projection_id)
        )
||||||| cdf0a5b61
=======
            edges.append(GraphEdge(source=principle_id, relation_type='governs', target=subject_id))
        for proof_id in _string_list(principle_row.get('blocking_proof_set_ids')):
            edges.append(
                GraphEdge(source=principle_id, relation_type='blocked_by', target=proof_id)
            )
        for proof_id in _string_list(principle_row.get('full_proof_set_ids')):
            edges.append(
                GraphEdge(source=principle_id, relation_type='validated_by', target=proof_id)
            )
    return edges


def _exception_edges(
    graph_exceptions: List[Dict[str, object]],
) -> List[GraphEdge]:
    edges = []
    for exception_row in graph_exceptions:
        exception_id = str(exception_row.get('id') or '').strip()
        for principle_id in _string_list(exception_row.get('principle_ids')):
            edges.append(
                GraphEdge(source=exception_id, relation_type='waives', target=principle_id)
            )
    return edges


def _transition_edges(
    transition_row: Dict[str, object],
) -> List[GraphEdge]:
    transition_id = str(transition_row.get('id') or '').strip()
    if not transition_id:
        return []
    edges = []
    for subject_id in _string_list(transition_row.get('subject_ids')):
        edges.append(GraphEdge(source=subject_id, relation_type='routes_to', target=transition_id))
    for claim_id in _string_list(transition_row.get('claim_ids')):
        edges.append(GraphEdge(source=claim_id, relation_type='routes_to', target=transition_id))
    for principle_id in _string_list(transition_row.get('principle_ids')):
        edges.append(GraphEdge(source=principle_id, relation_type='guards', target=transition_id))
    for proof_id in _string_list(transition_row.get('proof_set_ids')):
        edges.append(GraphEdge(source=transition_id, relation_type='proves', target=proof_id))
    for projection_id in _string_list(transition_row.get('projection_ids')):
        edges.append(GraphEdge(source=transition_id, relation_type='derives', target=projection_id))
>>>>>>> dev
    return edges


def _compile_graph_principles(
    profile: Dict[str, object],
    principles_payload: Dict[str, object],
    principles: Dict[str, Dict[str, object]],
) -> List[Dict[str, object]]:
    graph_principles = []
    for principle_id in _principle_ids_in_order(principles_payload):
        principle_entry = principles[principle_id]
        blocking_proofs = list(_string_list(principle_entry.get('blocking_proof_sets')))
        full_proofs = list(_string_list(principle_entry.get('full_proof_sets')))
        governed_subject_ids = _governed_subject_ids(profile, principle_entry)
        governed_claim_ids = _governed_claim_ids(profile, principle_entry)
        graph_principles.append(
            {
                'id': principle_id,
                'kind': str(principle_entry.get('kind') or ''),
                'owner': str(principle_entry.get('owner') or ''),
                'invariant': str(principle_entry.get('invariant') or ''),
                'truth_refs': list(_string_list(principle_entry.get('truth_refs'))),
                'earliest_stage': str(principle_entry.get('earliest_stage') or ''),
                'governed_claim_ids': governed_claim_ids,
                'governed_subject_ids': governed_subject_ids,
                'blocking_proof_set_ids': blocking_proofs,
                'full_proof_set_ids': full_proofs,
                'construction_set_ids': list(
                    _string_list(principle_entry.get('construction_sets'))
                ),
                'telemetry_keys': list(_string_list(principle_entry.get('telemetry_keys'))),
                'exception_policy': str(principle_entry.get('exception_policy') or ''),
                'tool_backends': list(_string_list(principle_entry.get('tool_backends'))),
            }
        )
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
                'earliest_stage': str(proof_payload.get('earliest_stage') or ''),
                'supports_changed_only': bool(proof_payload.get('supports_changed_only')),
                'runtime_requirement': str(proof_payload.get('runtime_requirement') or ''),
                'commands': list(_string_list(proof_payload.get('commands'))),
                'path_scopes': list(_string_list(proof_payload.get('path_scopes'))),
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
                'derive_commands': list(_string_list(projection_payload.get('derive_commands'))),
                'drift_check_commands': list(
                    _string_list(projection_payload.get('drift_check_commands'))
                ),
            }
        )
    return graph_projections


def _active_exception_entries(
    profile: Dict[str, object],
    payload: Dict[str, object],
) -> List[Dict[str, object]]:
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
                    'subject_id': _exception_subject_id(profile, item_payload),
                    'claim_id': _exception_claim_id(profile, item_payload),
                    'principle_ids': list(_string_list(item_payload.get('principle_ids'))),
                    'tool_backend_ids': list(_string_list(item_payload.get('tool_backend_ids'))),
                    'owner': str(item_payload.get('owner') or ''),
                    'reason': str(item_payload.get('reason') or ''),
                    'expires_utc': str(item_payload.get('expires_utc') or ''),
                    'active': True,
                }
            )
    return entries


def _validate_compiled_graph(graph: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    kernel = _compiled_graph_kernel_from_payload(graph, issues)
    if kernel is None:
        return issues
    for issue in kernel.validate_references():
        if issue.startswith('graph edge references unknown source: '):
            issues.append(
                issue.replace(
                    'graph edge references unknown source: ',
                    'compiled graph relationship references unknown source: ',
                )
            )
            continue
        if issue.startswith('graph edge references unknown target: '):
            issues.append(
                issue.replace(
                    'graph edge references unknown target: ',
                    'compiled graph relationship references unknown target: ',
                )
            )
            continue
        issues.append(issue)
    return issues


def _compiled_graph_kernel_from_payload(
    graph: Dict[str, object],
    issues: List[str],
) -> Optional[GraphKernel]:
    nodes: List[GraphNode] = []
    for key, kind in _GRAPH_SECTION_KINDS.items():
        raw_items = graph.get(key, [])
        if not isinstance(raw_items, list):
            issues.append(f'compiled graph field {key} must be a list.')
            continue
        for item in raw_items:
            if not isinstance(item, dict):
                issues.append(f'compiled graph field {key} contains a non-object entry.')
                continue
            item_id = str(_mapping(item, label='compiled graph node').get('id') or '').strip()
            if not item_id:
                continue
            nodes.append(GraphNode(node_id=item_id, kind=kind))
    relationships = graph.get('relationships')
    if not isinstance(relationships, list):
        issues.append('compiled graph field relationships must be a list.')
        return None
    edges: List[GraphEdge] = []
    for relationship in relationships:
        if not isinstance(relationship, dict):
            issues.append('compiled graph contains a non-object relationship.')
            continue
        relationship_payload = _mapping(relationship, label='compiled graph relationship')
        source = str(relationship_payload.get('from') or '').strip()
        relation_type = str(relationship_payload.get('type') or '').strip()
        target = str(relationship_payload.get('to') or '').strip()
        if not source or not relation_type or not target:
            issues.append('compiled graph relationship must declare non-empty from, type, and to.')
            continue
<<<<<<< HEAD
        edges.append(
            GraphEdge(source=source, relation_type=relation_type, target=target)
        )
||||||| cdf0a5b61
        if source and source not in node_ids:
            issues.append(f'compiled graph relationship references unknown source: {source}')
        if target and target not in node_ids:
            issues.append(f'compiled graph relationship references unknown target: {target}')
    return issues
=======
        edges.append(GraphEdge(source=source, relation_type=relation_type, target=target))
>>>>>>> dev
    return GraphKernel().with_nodes(nodes).with_edges(edges, strict=False)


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
    if not str(graph.get('generated_at_utc') or '').strip():
        issues.append('compiled graph generated_at_utc must be non-empty.')
    return issues
