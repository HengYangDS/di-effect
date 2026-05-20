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

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

CHANGED_SCOPE_PROOF_GRAPH_SCHEMA_VERSION = 'di-effect.changed-scope-proof-graph.v1'
CHANGED_SCOPE_SUBJECT = 'repo.policy.changed_scope'
RULE_SOURCE_EXACTLY_ONE = 'changed_scope.source.exactly_one'
ARTIFACT_PACKET_KINDS = (
    'SubjectCard',
    'RoleMembrane',
    'RuleArtifact',
    'ProofSeed',
    'EvidenceBundle',
    'AgentCapsule',
)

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
