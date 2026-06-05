"""Tests for shared framework role membrane contracts."""

from di_effect_contracts.repo.providers.frameworks import FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION
from di_effect_contracts.repo.providers.frameworks import ROLE_KIND_PROOF_TOOL
from di_effect_contracts.repo.providers.frameworks import SUPPORT_STATUS_CURRENT_LTS
from di_effect_contracts.repo.providers.frameworks import build_framework_role_membrane
from di_effect_contracts.repo.providers.frameworks import validate_framework_role_membrane
from di_effect_contracts.repo.providers.frameworks import validate_framework_role_membranes


def test_framework_role_membrane_projects_schema_and_normalized_fields() -> None:
    membrane = build_framework_role_membrane(
        membrane_id=' membrane.proof.pants ',
        domain=' system.proof ',
        owner_package='di-effect-tooling',
        owner_ref='di_effect_tooling.repo.architecture.runtime.terminal_contract',
        framework='pants',
        role='proof graph target selection',
        role_kind=ROLE_KIND_PROOF_TOOL,
        canonical_inputs=[' SubjectGraphIR ', 'ProofGraphIR'],
        runtime_outputs=['pants target selection'],
        proof_obligations=['changed-scope-parity'],
        fallback_path='repo proof commands',
        warm_alternate='current changed-scope planner',
        cold_exit_substrate='pytest and ruff commands',
        forbidden_ownership=['semantic-subject-truth'],
        deletion_test='Pants can be disabled while repo proof commands still run.',
        agent_budget_note='Use generated target packets.',
        performance_note='Measure changed-proof latency before promotion.',
    )

    assert validate_framework_role_membrane(membrane) == ()
    assert membrane.to_dict() == {
        'schema_version': FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION,
        'membrane_id': 'membrane.proof.pants',
        'domain': 'system.proof',
        'owner_package': 'di-effect-tooling',
        'owner_ref': 'di_effect_tooling.repo.architecture.runtime.terminal_contract',
        'framework': 'pants',
        'role': 'proof graph target selection',
        'role_kind': 'proof_tool',
        'support_status': 'target-design',
        'canonical_inputs': ['SubjectGraphIR', 'ProofGraphIR'],
        'runtime_outputs': ['pants target selection'],
        'proof_obligations': ['changed-scope-parity'],
        'fallback_path': 'repo proof commands',
        'warm_alternate': 'current changed-scope planner',
        'cold_exit_substrate': 'pytest and ruff commands',
        'forbidden_ownership': ['semantic-subject-truth'],
        'deletion_test': 'Pants can be disabled while repo proof commands still run.',
        'agent_budget_note': 'Use generated target packets.',
        'performance_note': 'Measure changed-proof latency before promotion.',
        'promotion_evidence_refs': [],
        'metadata': {},
    }


def test_framework_role_membrane_validation_rejects_unsupported_status_and_role() -> None:
    membrane = build_framework_role_membrane(
        membrane_id='membrane.bad',
        domain='global',
        owner_package='di-effect-tooling',
        owner_ref='contract',
        framework='example',
        role='bad role',
        role_kind='runtime_owner',
        support_status='current',
        canonical_inputs=['InputIR'],
        runtime_outputs=['payload'],
        proof_obligations=['parity'],
        fallback_path='fallback',
        warm_alternate='alternate',
        cold_exit_substrate='cold exit',
        forbidden_ownership=['semantic-truth'],
        deletion_test='delete it',
        agent_budget_note='bounded refs',
        performance_note='measure it',
    )

    assert validate_framework_role_membrane(membrane) == (
        'membrane.bad uses unsupported role kind: runtime_owner',
        'membrane.bad uses unsupported support status: current',
        'membrane.bad must use a concrete owner domain rather than global',
    )


def test_framework_role_membrane_validation_requires_promotion_evidence() -> None:
    membrane = build_framework_role_membrane(
        membrane_id='membrane.current',
        domain='system.proof',
        owner_package='di-effect-tooling',
        owner_ref='contract',
        framework='pants',
        role='proof graph target selection',
        role_kind=ROLE_KIND_PROOF_TOOL,
        support_status=SUPPORT_STATUS_CURRENT_LTS,
        canonical_inputs=['SubjectGraphIR'],
        runtime_outputs=['selection'],
        proof_obligations=['parity'],
        fallback_path='fallback',
        warm_alternate='alternate',
        cold_exit_substrate='cold exit',
        forbidden_ownership=['semantic-truth'],
        deletion_test='delete it',
        agent_budget_note='bounded refs',
        performance_note='measure it',
    )

    assert validate_framework_role_membrane(membrane) == (
        'membrane.current current-lts support requires promotion evidence refs',
    )


def test_framework_role_membranes_validation_reports_required_missing_ids() -> None:
    assert validate_framework_role_membranes(
        (),
        required_membrane_ids=('membrane.proof.pants',),
        missing_label='terminal role membranes',
    ) == ('missing terminal role membranes: membrane.proof.pants',)
