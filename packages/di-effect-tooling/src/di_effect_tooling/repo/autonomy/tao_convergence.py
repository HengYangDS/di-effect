"""Tao-aligned convergence projection.

Responsibility: project anchor, coordinate, subject-closure, gate, evidence, and residual posture
for the global execution capsule.
Usage: import from ``execution_capsule`` when emitting bounded agent continuation context.
Boundary: read-only projection only; no filesystem IO, proof execution, provider execution, branch
mutation, OpenSpec mutation, or generated artifact writes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.autonomy.promotion_readiness_gates import artifact_graph_entries
from di_effect_tooling.repo.autonomy.promotion_readiness_gates import check_commands

# ============================================================================
# Types and Constants
# ============================================================================

TAO_CONVERGENCE_SCHEMA_VERSION = 'di-effect.tao-convergence.v1'
TAO_ANCHORS = ('tao', 'subject', 'transition', 'chronicle')
TAO_CHAIN = (
    'tao',
    'subject',
    'contract',
    'ir',
    'transition',
    'inscription',
    'chronicle',
    'evolve',
)
TAXONOMY_COORDINATE_AXES = (
    'subject_kind',
    'rail',
    'lifecycle_stage',
    'evidence_state',
)

# ============================================================================
# Public API
# ============================================================================


def build_tao_convergence_payload(
    *,
    governance_readiness: Mapping[str, object],
    capability_readiness: Mapping[str, object],
    design_prep_queue: Mapping[str, object],
    design_prep_deferred_packs: Mapping[str, object],
    promotion_readiness: Mapping[str, object],
    latest_promotion_proof: Mapping[str, object],
) -> Mapping[str, object]:
    """Return one bounded Tao-aligned convergence projection."""
    subject_rows = _subject_closure_rows(
        governance_readiness=governance_readiness,
        capability_readiness=capability_readiness,
        design_prep_queue=design_prep_queue,
        design_prep_deferred_packs=design_prep_deferred_packs,
        promotion_readiness=promotion_readiness,
        latest_promotion_proof=latest_promotion_proof,
    )
    gate_graph = _gate_graph_payload()
    return {
        'schema_version': TAO_CONVERGENCE_SCHEMA_VERSION,
        'scope': 'tao-aligned-system-convergence',
        'anchors': _anchors_payload(),
        'chain': list(TAO_CHAIN),
        'derived_grammar': {
            'di': 'subject assembly, capability injection, owner boundary, replacement boundary',
            'effect': 'transition action semantics, permission, proof, rollback, evidence, lowering',
            'openspec': 'transition lifecycle contract',
            'capsule': 'bounded Chronicle and proof projection',
        },
        'taxonomy_coordinate_model': _taxonomy_coordinate_model(),
        'subject_closure': {
            'row_count': len(subject_rows),
            'rows': subject_rows,
            'single_owner_rule': 'one subject resolves to one owner surface and proof closure',
        },
        'transition_grammar': _transition_grammar(),
        'gate_graph': gate_graph,
        'chronicle_first_evidence': _chronicle_first_payload(subject_rows),
        'openspec_upgrade': _openspec_upgrade_payload(),
        'residual_evolution': _residual_evolution_payload(
            design_prep_queue=design_prep_queue,
            design_prep_deferred_packs=design_prep_deferred_packs,
            latest_promotion_proof=latest_promotion_proof,
        ),
        'policy': {
            'read_only': True,
            'writes_artifacts': False,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'executes_proofs': False,
            'executes_providers': False,
            'promotes_deferred_post_lts': False,
        },
    }


def tao_convergence_summary_line(payload: Mapping[str, object]) -> str:
    """Return one compact summary line for the execution capsule."""
    subject_closure = _mapping(payload.get('subject_closure'))
    gate_graph = _mapping(payload.get('gate_graph'))
    residual = _mapping(payload.get('residual_evolution'))
    coordinates = _mapping(payload.get('taxonomy_coordinate_model'))
    return ('tao_convergence: anchors={} coordinates={} subjects={} gates={} residual={}').format(
        len(_sequence(payload.get('anchors'))),
        len(_sequence(coordinates.get('axes'))),
        subject_closure.get('row_count') or 0,
        gate_graph.get('gate_count') or 0,
        residual.get('next_residual') or '-',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _anchors_payload() -> Tuple[Mapping[str, object], ...]:
    return (
        {
            'anchor': 'tao',
            'owner_ref': 'system/tao.md',
            'role': 'judgment, compression, and boundary',
        },
        {
            'anchor': 'subject',
            'owner_ref': 'openspec/specs/*/spec.md plus package owner surfaces',
            'role': 'governed semantic object',
        },
        {
            'anchor': 'transition',
            'owner_ref': 'openspec/changes and transition pack contracts',
            'role': 'governed movement over subjects',
        },
        {
            'anchor': 'chronicle',
            'owner_ref': 'var/system/chronicle.jsonl and Chronicle-ready evidence refs',
            'role': 'judged execution truth',
        },
    )


def _taxonomy_coordinate_model() -> Mapping[str, object]:
    return {
        'axes': list(TAXONOMY_COORDINATE_AXES),
        'rule': 'coordinates classify derived projections; live spec paths remain owners',
        'owner_truth': 'openspec/specs/<capability>/spec.md and sibling capability.toml',
        'examples': [
            {
                'subject_kind': 'capability-pack',
                'rail': 'capability',
                'lifecycle_stage': 'current-lts-runtime',
                'evidence_state': 'proof-ref-present',
            },
            {
                'subject_kind': 'promotion-gate-graph',
                'rail': 'governance',
                'lifecycle_stage': 'publication-preflight',
                'evidence_state': 'fresh-proof-passed',
            },
        ],
    }


def _subject_closure_rows(
    *,
    governance_readiness: Mapping[str, object],
    capability_readiness: Mapping[str, object],
    design_prep_queue: Mapping[str, object],
    design_prep_deferred_packs: Mapping[str, object],
    promotion_readiness: Mapping[str, object],
    latest_promotion_proof: Mapping[str, object],
) -> Tuple[Mapping[str, object], ...]:
    rows = [
        _readiness_subject_row(
            governance_readiness,
            subject_kind='governance-gate',
            default_owner_refs=(
                'openspec/specs/kernel/spec.md',
                'openspec/specs/proof-lane-execution/spec.md',
            ),
        ),
        _readiness_subject_row(
            capability_readiness,
            subject_kind='capability-pack',
            default_owner_refs=('openspec/specs/data-platform/spec.md',),
        ),
        _design_prep_subject_row(
            design_prep_queue=design_prep_queue,
            design_prep_deferred_packs=design_prep_deferred_packs,
        ),
        _promotion_subject_row(
            promotion_readiness=promotion_readiness,
            latest_promotion_proof=latest_promotion_proof,
        ),
    ]
    return tuple(row for row in rows if row.get('subject_ref'))


def _readiness_subject_row(
    payload: Mapping[str, object],
    *,
    subject_kind: str,
    default_owner_refs: Sequence[str],
) -> Mapping[str, object]:
    selected = _mapping(payload.get('selected_slice'))
    current_state = _mapping(payload.get('current_state'))
    evidence_refs = _tokens(selected.get('evidence_refs'))
    owner_refs = evidence_refs or tuple(default_owner_refs)
    return {
        'subject_ref': selected.get('slice_id') or '',
        'subject_kind': subject_kind,
        'rail': selected.get('rail') or '',
        'lifecycle_stage': _lifecycle_stage(selected.get('implementation_status')),
        'evidence_state': 'proof-ref-present' if evidence_refs else 'proof-ref-missing',
        'owner_refs': list(owner_refs),
        'contract_refs': list(_tokens(selected.get('requires'))),
        'proof_refs': list(evidence_refs),
        'runtime_boundary': {
            'mutation_supported': bool(current_state.get('mutation_supported')),
            'provider_execution_supported': bool(current_state.get('provider_execution_supported')),
        },
    }


def _design_prep_subject_row(
    *,
    design_prep_queue: Mapping[str, object],
    design_prep_deferred_packs: Mapping[str, object],
) -> Mapping[str, object]:
    deferred_count = _int_token(
        _mapping(design_prep_queue.get('disposition_counts')).get('deferred_post_lts')
    )
    actionable_count = _int_token(design_prep_queue.get('current_lts_actionable_count'))
    pack_count = _int_token(design_prep_deferred_packs.get('pack_count'))
    if actionable_count > 0:
        subject_ref = 'design-prep.current-lts-actionable'
        lifecycle_stage = 'current-lts-actionable'
        evidence_state = 'queue-ref-present'
    elif deferred_count > 0:
        subject_ref = 'design-prep.deferred-post-lts'
        lifecycle_stage = 'deferred-post-lts'
        evidence_state = 'deferred-ledger-present' if pack_count else 'deferred-ledger-missing'
    else:
        subject_ref = 'design-prep.empty'
        lifecycle_stage = 'terminal-empty'
        evidence_state = 'no-residual'
    return {
        'subject_ref': subject_ref,
        'subject_kind': 'design-prep-residual',
        'rail': 'coordination',
        'lifecycle_stage': lifecycle_stage,
        'evidence_state': evidence_state,
        'owner_refs': [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/design_prep',
            'var/artifacts/coordination/design_prep_terminal_slices.json',
        ],
        'contract_refs': ['design-prep-terminal-account'],
        'proof_refs': list(_tokens(design_prep_deferred_packs.get('pack_ids'))),
        'runtime_boundary': {
            'current_lts_actionable_count': actionable_count,
            'deferred_post_lts_count': deferred_count,
            'deferred_pack_count': pack_count,
        },
    }


def _promotion_subject_row(
    *,
    promotion_readiness: Mapping[str, object],
    latest_promotion_proof: Mapping[str, object],
) -> Mapping[str, object]:
    proof_ref = str(latest_promotion_proof.get('proof_ref') or '').strip()
    return {
        'subject_ref': 'promotion.strict-publication',
        'subject_kind': 'promotion-gate-graph',
        'rail': 'governance',
        'lifecycle_stage': promotion_readiness.get('stage') or 'publication-preflight',
        'evidence_state': _promotion_evidence_state(latest_promotion_proof),
        'owner_refs': [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness_gates.py',
            'openspec/specs/proof-lane-execution/spec.md',
        ],
        'contract_refs': ['strict-promotion-readiness'],
        'proof_refs': [proof_ref] if proof_ref else [],
        'runtime_boundary': {
            'promotion_ready': bool(promotion_readiness.get('promotion_ready')),
            'blocking_gate_count': len(_sequence(promotion_readiness.get('blocking_gates'))),
            'proof_fresh': bool(latest_promotion_proof.get('fresh')),
        },
    }


def _transition_grammar() -> Mapping[str, object]:
    return {
        'openspec_layer': 'transition lifecycle contract',
        'effect_layer': 'transition action semantics and side-effect classification',
        'di_layer': 'subject capability assembly and adapter replacement boundary',
        'inscription_layer': 'artifact refs, proof refs, and Chronicle-ready event refs',
        'parallel_authority_allowed': False,
    }


def _gate_graph_payload() -> Mapping[str, object]:
    gates = check_commands(artifact_graph_entries())
    gate_ids = tuple(gate.gate_id for gate in gates)
    return {
        'source': 'promotion-readiness',
        'owner_ref': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/'
            'promotion_readiness_gates.py'
        ),
        'stage_projections': ['task-closeout', 'publication', 'strict-push'],
        'gate_count': len(gate_ids),
        'gate_ids': list(gate_ids),
        'full_policy_left_shifted': 'policy-full' in gate_ids,
        'residual_rule': 'repeated strict-push failures move earlier into readiness gates',
    }


def _chronicle_first_payload(subject_rows: Sequence[Mapping[str, object]]) -> Mapping[str, object]:
    evidence_refs = []
    for row in subject_rows:
        evidence_refs.extend(str(ref) for ref in _sequence(row.get('proof_refs')) if str(ref))
    return {
        'truth_rule': 'Chronicle wins about facts; normative sources win about intent',
        'chronicle_ref': 'var/system/chronicle.jsonl',
        'projection_rule': 'capsules and proofs are bounded projections or inputs to Chronicle',
        'evidence_ref_count': len(evidence_refs),
        'evidence_ref_preview': evidence_refs[:4],
    }


def _openspec_upgrade_payload() -> Mapping[str, object]:
    return {
        'status': 'deferred-governed-evaluation',
        'current_lts_upgrade_claim': False,
        'decision_rule': 'upgrade only when official semantics reduce lifecycle entropy',
        'required_checks': [
            'official CLI behavior matrix',
            'archive layout compatibility',
            'strict validation semantics',
            'taxonomy projection drift',
            'py36+ LTS compatibility boundary',
        ],
        'suggested_task_branch': 'task/openspec-version-upgrade-evaluation',
    }


def _residual_evolution_payload(
    *,
    design_prep_queue: Mapping[str, object],
    design_prep_deferred_packs: Mapping[str, object],
    latest_promotion_proof: Mapping[str, object],
) -> Mapping[str, object]:
    if not bool(latest_promotion_proof.get('fresh')):
        next_residual = 'refresh-promotion-proof'
        next_action = 'record fresh promotion readiness proof before strict publication'
        autocontinue = True
    elif _int_token(design_prep_queue.get('current_lts_actionable_count')) > 0:
        next_residual = 'absorb-current-lts-design-prep'
        next_action = 'open the next bounded design-prep absorption slice'
        autocontinue = True
    elif _int_token(design_prep_deferred_packs.get('deferred_post_lts_count')) > 0:
        next_residual = 'post-lts-deferred-pack-evaluation'
        next_action = 'retain post-LTS deferred packs until compatibility floor changes'
        autocontinue = False
    else:
        next_residual = 'policy-residual-scan'
        next_action = 'inspect policy and Chronicle residuals for the next convergence slice'
        autocontinue = False
    return {
        'method': 'observe residuals -> resolve subject -> compact owner -> prove -> chronicle',
        'next_residual': next_residual,
        'next_action': next_action,
        'autocontinue_allowed': autocontinue,
    }


def _lifecycle_stage(status: object) -> str:
    token = str(status or '').strip()
    if token.startswith('landed-current-lts'):
        return 'current-lts-landed'
    if token:
        return token
    return 'current-lts-active'


def _promotion_evidence_state(latest_promotion_proof: Mapping[str, object]) -> str:
    status = str(latest_promotion_proof.get('status') or 'missing').strip()
    if status == 'passed' and bool(latest_promotion_proof.get('fresh')):
        return 'fresh-proof-passed'
    if status:
        return f'proof-{status}'
    return 'proof-missing'


def _tokens(value: object) -> Tuple[str, ...]:
    return tuple(str(row).strip() for row in _sequence(value) if str(row).strip())


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
