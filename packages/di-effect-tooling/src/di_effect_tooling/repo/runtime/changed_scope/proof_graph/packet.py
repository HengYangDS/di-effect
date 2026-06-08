"""Changed-scope proof graph pilot contracts.

Responsibility: compare advisory proof-graph backend closure with the repo-local changed-scope
baseline and emit one replayable evidence packet.
Usage: import from proof-lane tests and future advisory backend pilots.
Boundary: comparison and payload construction only; no backend execution, file IO, or promotion.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

CHANGED_SCOPE_PROOF_GRAPH_SCHEMA_VERSION = 'di-effect.changed-scope-proof-graph.v1'
PROOF_DELIVERY_CONTRACT_PACK_SCHEMA_VERSION = 'di-effect.proof-delivery-contract-pack.v1'
CHANGED_SCOPE_SUBJECT = 'repo.policy.changed_scope'
PROOF_DELIVERY_SUBJECT = 'repo.proof_delivery.changed_scope'
RULE_SOURCE_EXACTLY_ONE = 'changed_scope.source.exactly_one'
ARTIFACT_PACKET_KINDS = (
    'SubjectCard',
    'RoleMembrane',
    'RuleArtifact',
    'ProofSeed',
    'EvidenceBundle',
    'AgentCapsule',
)
PROOF_DELIVERY_NEGATIVE_PROMOTION_GATES = (
    'proof-graph.false-negatives-zero',
    'delivery.evidence-parity-proven',
    'repo-local.rollback-remains-executable',
    'backend.semantic-truth-forbidden',
    'runtime.activation-forbidden',
)
PROOF_DELIVERY_HANDLER_BACKENDS = ('pants', 'dagger')

# ============================================================================
# Public API
# ============================================================================


@frozen
class ChangedScopeClosure:
    """One changed-scope proof closure projection."""

    source: str
    policy_gates: tuple[str, ...] = field(factory=tuple, converter=tuple)
    test_ids: tuple[str, ...] = field(factory=tuple, converter=tuple)
    skipped_targets: tuple[str, ...] = field(factory=tuple, converter=tuple)
    target_ids: tuple[str, ...] = field(factory=tuple, converter=tuple)
    metadata: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize closure token fields after construction."""
        object.__setattr__(self, 'policy_gates', _tokens(self.policy_gates))
        object.__setattr__(self, 'test_ids', _tokens(self.test_ids))
        object.__setattr__(self, 'skipped_targets', _tokens(self.skipped_targets))
        object.__setattr__(self, 'target_ids', _tokens(self.target_ids))
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))

    def to_dict(self) -> dict:
        """Return a JSON-friendly closure projection."""
        return {
            'source': self.source,
            'policy_gates': list(self.policy_gates),
            'test_ids': list(self.test_ids),
            'skipped_targets': list(self.skipped_targets),
            'target_ids': list(self.target_ids),
            'metadata': dict(self.metadata),
        }


@frozen
class ChangedScopeRoleMembrane:
    """Role membrane for one advisory changed-scope proof graph backend."""

    backend_id: str
    canonical_inputs: tuple[str, ...] = (
        'governance-facts',
        'repo-local-changed-scope-baseline',
    )
    candidate_outputs: tuple[str, ...] = (
        'selected-policy-gates',
        'selected-tests',
        'skipped-target-explanations',
    )
    forbidden_ownership: tuple[str, ...] = (
        'subject-identity',
        'package-ownership',
        'policy-meaning',
        'python-epoch-truth',
        'chronicle-facts',
    )
    rollback_path: str = 'repo-local changed-scope planner'
    deletion_test: str = 'candidate backend can be removed while repo-local closure still runs'

    def to_dict(self) -> dict:
        """Return a JSON-friendly role membrane projection."""
        return {
            'backend_id': self.backend_id,
            'canonical_inputs': list(self.canonical_inputs),
            'candidate_outputs': list(self.candidate_outputs),
            'forbidden_ownership': list(self.forbidden_ownership),
            'rollback_path': self.rollback_path,
            'deletion_test': self.deletion_test,
        }


def compare_changed_scope_proof_closures(
    *,
    baseline: ChangedScopeClosure,
    candidate: ChangedScopeClosure,
) -> Mapping[str, object]:
    """Compare candidate proof closure against the repo-local baseline."""
    missing_policy_gates = _missing(baseline.policy_gates, candidate.policy_gates)
    missing_tests = _missing(baseline.test_ids, candidate.test_ids)
    missing_targets = _missing(baseline.target_ids, candidate.target_ids)
    missing_skipped_targets = _missing(baseline.skipped_targets, candidate.skipped_targets)
    extra_policy_gates = _extra(baseline.policy_gates, candidate.policy_gates)
    extra_tests = _extra(baseline.test_ids, candidate.test_ids)
    extra_targets = _extra(baseline.target_ids, candidate.target_ids)
    false_negatives = (
        list(missing_policy_gates)
        + list(missing_tests)
        + list(missing_targets)
        + list(missing_skipped_targets)
    )
    false_positives = list(extra_policy_gates) + list(extra_tests) + list(extra_targets)
    return {
        'baseline': baseline.to_dict(),
        'candidate': candidate.to_dict(),
        'missing_policy_gates': list(missing_policy_gates),
        'missing_tests': list(missing_tests),
        'missing_targets': list(missing_targets),
        'missing_skipped_targets': list(missing_skipped_targets),
        'extra_policy_gates': list(extra_policy_gates),
        'extra_tests': list(extra_tests),
        'extra_targets': list(extra_targets),
        'false_negative_count': len(false_negatives),
        'false_positive_count': len(false_positives),
        'promotion_status': 'blocked' if false_negatives else 'advisory-pass',
    }


def build_proof_delivery_pilot_contract_pack(
    *,
    baseline: ChangedScopeClosure,
    pants_candidate: ChangedScopeClosure,
    delivery_evidence_parity: bool = False,
    transition_plan_id: str = 'transition.changed-scope-proof-delivery',
    evidence_ref: str = 'var/evidence/changed-scope/proof-delivery-contract-pack.json',
) -> Mapping[str, object]:
    """Build one advisory Pants/Dagger proof-delivery contract pack."""
    proof_graph_packet = build_changed_scope_proof_graph_packet(
        backend_id='pants',
        baseline=baseline,
        candidate=pants_candidate,
        evidence_ref=evidence_ref,
    )
    blockers = _proof_delivery_promotion_blockers(
        proof_graph_packet=proof_graph_packet,
        delivery_evidence_parity=delivery_evidence_parity,
    )
    return {
        'schema_version': PROOF_DELIVERY_CONTRACT_PACK_SCHEMA_VERSION,
        'subject': PROOF_DELIVERY_SUBJECT,
        'support_claim': 'target-contract-only',
        'active_runtime_truth': False,
        'transition_plan': {
            'transition_plan_id': transition_plan_id,
            'semantic_authority_ref': 'repo-owned TransitionPlanIR',
            'handler_runtime_truth': False,
        },
        'handler_membranes': [_pants_delivery_membrane(), _dagger_delivery_membrane()],
        'proof_graph_packet': proof_graph_packet,
        'delivery_evidence': {
            'evidence_ref': evidence_ref,
            'dagger_runtime_executed': False,
            'delivery_evidence_parity': bool(delivery_evidence_parity),
            'fallback_command_refs': [
                'di-effect repo check layout module-layout',
                'di-effect repo openspec official validate --all',
            ],
        },
        'negative_promotion_gates': list(PROOF_DELIVERY_NEGATIVE_PROMOTION_GATES),
        'promotion': {
            'advisory_promotion_allowed': not blockers,
            'runtime_activation_allowed': False,
            'blockers': blockers,
        },
        'agent_capsule': {
            'summary': 'Pants and Dagger proof-delivery pilot contract pack',
            'inspection_order': [
                'subject',
                'handler_membranes',
                'proof_graph_packet.evidence_bundle.comparison',
                'delivery_evidence',
                'promotion.blockers',
            ],
            'token_budget_note': 'Inspect ids, gates, and blockers; do not open backend logs.',
            'cold_start_refs': [
                'di-effect repo architecture terminal-capsule --check',
                'python -m pytest --no-cov tests/unit/di_effect_tooling/repo/runtime/changed_scope/proof_graph/test_packet.py',
            ],
        },
    }


def validate_proof_delivery_pilot_contract_pack(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return validation issues for one proof-delivery pilot contract pack."""
    issues = []
    if payload.get('schema_version') != PROOF_DELIVERY_CONTRACT_PACK_SCHEMA_VERSION:
        issues.append('proof delivery contract pack schema_version mismatch')
    if payload.get('subject') != PROOF_DELIVERY_SUBJECT:
        issues.append('proof delivery contract pack subject mismatch')
    if payload.get('support_claim') != 'target-contract-only':
        issues.append('proof delivery contract pack support_claim must stay target-contract-only')
    if payload.get('active_runtime_truth') is not False:
        issues.append('proof delivery contract pack active_runtime_truth must be false')
    issues.extend(_validate_proof_delivery_membranes(payload))
    issues.extend(_validate_proof_delivery_promotion(payload))
    return tuple(issues)


def build_changed_scope_proof_graph_packet(
    *,
    backend_id: str,
    baseline: ChangedScopeClosure,
    candidate: ChangedScopeClosure,
    evidence_ref: str = 'var/evidence/changed-scope/proof-graph.json',
) -> Mapping[str, object]:
    """Build one replayable advisory proof graph packet."""
    membrane = ChangedScopeRoleMembrane(backend_id=backend_id)
    comparison = compare_changed_scope_proof_closures(baseline=baseline, candidate=candidate)
    return {
        'schema_version': CHANGED_SCOPE_PROOF_GRAPH_SCHEMA_VERSION,
        'subject': CHANGED_SCOPE_SUBJECT,
        'artifact_packet_kinds': list(ARTIFACT_PACKET_KINDS),
        'subject_card': {
            'subject': CHANGED_SCOPE_SUBJECT,
            'owners': ['repo.runtime.changed_scope', 'repo.policy.changed_scope'],
            'canonical_transport': 'governance-facts',
        },
        'role_membrane': membrane.to_dict(),
        'rule_artifact': {
            'rule_id': RULE_SOURCE_EXACTLY_ONE,
            'canonical_authority_ref': 'repo-owned-rule-artifact',
            'backend_native_truth': False,
        },
        'proof_seed': {
            'baseline_source': baseline.source,
            'candidate_source': candidate.source,
            'thresholds': {'false_negatives': 0},
        },
        'evidence_bundle': {
            'evidence_ref': evidence_ref,
            'comparison': comparison,
            'rollback_path': membrane.rollback_path,
        },
        'agent_capsule': {
            'summary': 'changed-scope proof graph advisory packet',
            'next_action': 'keep candidate advisory until false negatives are zero',
            'cold_start_refs': [
                'di-effect repo changed-scope materialize-governance-facts',
                'di-effect repo changed-scope paths --require-bound',
            ],
        },
        'promotion_allowed': comparison['false_negative_count'] == 0,
        'active_runtime_truth': False,
    }


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ProofDeliveryHandlerMembrane:
    """Handler membrane for one advisory proof-delivery backend."""

    backend_id: str
    role: str
    canonical_inputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    runtime_outputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    proof_obligations: tuple[str, ...] = field(factory=tuple, converter=tuple)
    forbidden_ownership: tuple[str, ...] = (
        'subject-identity',
        'proof-selection-truth',
        'transition-semantics',
        'chronicle-facts',
    )
    rollback_path: str = 'repo-local changed-scope planner and command-plane proof gates'
    deletion_test: str = 'backend can be removed while repo-local proof delivery still runs'
    support_status: str = 'target-design'

    def to_dict(self) -> dict:
        """Return a JSON-friendly handler membrane projection."""
        return {
            'backend_id': self.backend_id,
            'role': self.role,
            'canonical_inputs': list(self.canonical_inputs),
            'runtime_outputs': list(self.runtime_outputs),
            'proof_obligations': list(self.proof_obligations),
            'forbidden_ownership': list(self.forbidden_ownership),
            'rollback_path': self.rollback_path,
            'deletion_test': self.deletion_test,
            'support_status': self.support_status,
        }


def _tokens(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        items: Sequence[object] = (value,)
    elif isinstance(value, Sequence):
        items = value
    else:
        items = ()
    return tuple(str(item).strip() for item in items if str(item).strip())


def _missing(baseline: Sequence[str], candidate: Sequence[str]) -> tuple[str, ...]:
    candidate_set = set(candidate)
    return tuple(item for item in baseline if item not in candidate_set)


def _extra(baseline: Sequence[str], candidate: Sequence[str]) -> tuple[str, ...]:
    baseline_set = set(baseline)
    return tuple(item for item in candidate if item not in baseline_set)


def _pants_delivery_membrane() -> dict:
    return _ProofDeliveryHandlerMembrane(
        backend_id='pants',
        role='proof graph target selector',
        canonical_inputs=('SubjectGraphIR', 'ProofGraphIR', 'changed file set'),
        runtime_outputs=('advisory target selection', 'proof selection evidence'),
        proof_obligations=('changed-scope-parity', 'no-false-negative-selection'),
    ).to_dict()


def _dagger_delivery_membrane() -> dict:
    return _ProofDeliveryHandlerMembrane(
        backend_id='dagger',
        role='containerized proof delivery handler',
        canonical_inputs=('TransitionPlanIR', 'ProofGraphIR', 'container profile'),
        runtime_outputs=('advisory delivery packet', 'delivery evidence refs'),
        proof_obligations=('local-hosted-parity', 'evidence-output-parity'),
    ).to_dict()


def _proof_delivery_promotion_blockers(
    *,
    proof_graph_packet: Mapping[str, object],
    delivery_evidence_parity: bool,
) -> list[str]:
    blockers = []
    if proof_graph_packet.get('promotion_allowed') is not True:
        blockers.append('proof-graph.false-negatives-present')
    if not delivery_evidence_parity:
        blockers.append('delivery.evidence-parity-unproven')
    if proof_graph_packet.get('active_runtime_truth') is not False:
        blockers.append('backend.semantic-truth-claimed')
    return blockers


def _validate_proof_delivery_membranes(payload: Mapping[str, object]) -> tuple[str, ...]:
    rows = payload.get('handler_membranes')
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
        return ('proof delivery contract pack handler_membranes must be a list',)
    backend_ids: set[str] = set()
    for row in rows:
        row_mapping = _mapping(row)
        backend_id = row_mapping.get('backend_id')
        if backend_id:
            backend_ids.add(str(backend_id))
    missing = tuple(
        backend for backend in PROOF_DELIVERY_HANDLER_BACKENDS if backend not in backend_ids
    )
    if missing:
        return (f'proof delivery contract pack missing handler membranes: {list(missing)!r}',)
    return ()


def _validate_proof_delivery_promotion(payload: Mapping[str, object]) -> tuple[str, ...]:
    issues = []
    raw_promotion = payload.get('promotion')
    if not isinstance(raw_promotion, Mapping):
        return ('proof delivery contract pack missing promotion block',)
    promotion = cast('Mapping[str, object]', raw_promotion)
    if promotion.get('runtime_activation_allowed') is not False:
        issues.append('proof delivery contract pack runtime activation must stay forbidden')
    blockers = promotion.get('blockers')
    if not isinstance(blockers, Sequence) or isinstance(blockers, (str, bytes)):
        issues.append('proof delivery contract pack promotion blockers must be a list')
    raw_proof_graph_packet = payload.get('proof_graph_packet')
    if not isinstance(raw_proof_graph_packet, Mapping):
        issues.append('proof delivery contract pack proof_graph_packet must be a mapping')
    else:
        proof_graph_packet = cast('Mapping[str, object]', raw_proof_graph_packet)
        if proof_graph_packet.get('active_runtime_truth') is not False:
            issues.append(
                'proof delivery contract pack proof graph packet must not claim runtime truth'
            )
    return tuple(issues)


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}
