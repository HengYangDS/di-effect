"""Tests for changed-scope proof graph comparison packets."""

from di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet import ChangedScopeClosure
from di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet import (
    build_changed_scope_proof_graph_packet,
)
from di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet import (
    build_proof_delivery_pilot_contract_pack,
)
from di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet import (
    compare_changed_scope_proof_closures,
)
from di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet import (
    validate_proof_delivery_pilot_contract_pack,
)


def test_changed_scope_proof_graph_blocks_false_negative_promotion() -> None:
    baseline = ChangedScopeClosure(
        source='repo-local',
        policy_gates=('module-layout', 'openspec-delta'),
        test_ids=('tests/unit/test_changed.py',),
        target_ids=('pkg:di-effect-tooling',),
    )
    candidate = ChangedScopeClosure(
        source='pants-advisory',
        policy_gates=('module-layout',),
        test_ids=(),
        target_ids=('pkg:di-effect-tooling',),
    )

    comparison = compare_changed_scope_proof_closures(baseline=baseline, candidate=candidate)

    assert comparison['promotion_status'] == 'blocked'
    assert comparison['missing_policy_gates'] == ['openspec-delta']
    assert comparison['missing_tests'] == ['tests/unit/test_changed.py']
    assert comparison['false_negative_count'] == 2


def test_changed_scope_closure_normalizes_metadata_mapping() -> None:
    closure = ChangedScopeClosure(
        source='repo-local',
        metadata={'target': 'pkg:di-effect-tooling'},
    )

    assert closure.metadata == {'target': 'pkg:di-effect-tooling'}
    assert closure.to_dict()['metadata'] == {'target': 'pkg:di-effect-tooling'}


def test_changed_scope_proof_graph_packet_preserves_repo_local_truth() -> None:
    baseline = ChangedScopeClosure(
        source='repo-local',
        policy_gates=('module-layout',),
        test_ids=('tests/unit/test_changed.py',),
        skipped_targets=('docs-only',),
        target_ids=('pkg:di-effect-tooling',),
    )
    candidate = ChangedScopeClosure(
        source='pants-advisory',
        policy_gates=('module-layout',),
        test_ids=('tests/unit/test_changed.py',),
        skipped_targets=('docs-only',),
        target_ids=('pkg:di-effect-tooling',),
    )

    packet = build_changed_scope_proof_graph_packet(
        backend_id='pants',
        baseline=baseline,
        candidate=candidate,
    )

    assert packet['artifact_packet_kinds'] == [
        'SubjectCard',
        'RoleMembrane',
        'RuleArtifact',
        'ProofSeed',
        'EvidenceBundle',
        'AgentCapsule',
    ]
    assert packet['promotion_allowed'] is True
    assert packet['active_runtime_truth'] is False
    assert packet['rule_artifact']['canonical_authority_ref'] == 'repo-owned-rule-artifact'
    assert packet['role_membrane']['forbidden_ownership'] == [
        'subject-identity',
        'package-ownership',
        'policy-meaning',
        'python-epoch-truth',
        'chronicle-facts',
    ]
    assert packet['evidence_bundle']['rollback_path'] == 'repo-local changed-scope planner'


def test_proof_delivery_contract_pack_blocks_pants_false_negatives() -> None:
    baseline = ChangedScopeClosure(
        source='repo-local',
        policy_gates=('module-layout', 'openspec-delta'),
        test_ids=('tests/unit/test_changed.py',),
        target_ids=('pkg:di-effect-tooling',),
    )
    pants_candidate = ChangedScopeClosure(
        source='pants-advisory',
        policy_gates=('module-layout',),
        test_ids=('tests/unit/test_changed.py',),
        target_ids=('pkg:di-effect-tooling',),
    )

    pack = build_proof_delivery_pilot_contract_pack(
        baseline=baseline,
        pants_candidate=pants_candidate,
        delivery_evidence_parity=True,
    )

    assert validate_proof_delivery_pilot_contract_pack(pack) == ()
    assert pack['promotion']['advisory_promotion_allowed'] is False
    assert pack['promotion']['runtime_activation_allowed'] is False
    assert pack['promotion']['blockers'] == ['proof-graph.false-negatives-present']
    assert pack['proof_graph_packet']['evidence_bundle']['comparison']['missing_policy_gates'] == [
        'openspec-delta'
    ]


def test_proof_delivery_contract_pack_blocks_missing_dagger_parity() -> None:
    baseline = ChangedScopeClosure(
        source='repo-local',
        policy_gates=('module-layout',),
        test_ids=('tests/unit/test_changed.py',),
        target_ids=('pkg:di-effect-tooling',),
    )

    pack = build_proof_delivery_pilot_contract_pack(
        baseline=baseline,
        pants_candidate=baseline,
    )

    assert validate_proof_delivery_pilot_contract_pack(pack) == ()
    assert pack['delivery_evidence']['dagger_runtime_executed'] is False
    assert pack['promotion']['advisory_promotion_allowed'] is False
    assert pack['promotion']['blockers'] == ['delivery.evidence-parity-unproven']


def test_proof_delivery_contract_pack_allows_advisory_only_when_negative_gates_pass() -> None:
    baseline = ChangedScopeClosure(
        source='repo-local',
        policy_gates=('module-layout',),
        test_ids=('tests/unit/test_changed.py',),
        skipped_targets=('docs-only',),
        target_ids=('pkg:di-effect-tooling',),
    )

    pack = build_proof_delivery_pilot_contract_pack(
        baseline=baseline,
        pants_candidate=baseline,
        delivery_evidence_parity=True,
    )

    membranes = {row['backend_id']: row for row in pack['handler_membranes']}
    assert validate_proof_delivery_pilot_contract_pack(pack) == ()
    assert set(membranes) == {'pants', 'dagger'}
    assert membranes['pants']['support_status'] == 'target-design'
    assert membranes['dagger']['support_status'] == 'target-design'
    assert pack['promotion']['advisory_promotion_allowed'] is True
    assert pack['promotion']['runtime_activation_allowed'] is False
    assert pack['active_runtime_truth'] is False
