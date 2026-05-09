"""Tests for ``di_effect_contracts.repo.governance.kernel`` contracts."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.governance.kernel.errors import build_governance_error
from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.plans import build_governance_plan
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_contracts.repo.governance.kernel.subjects import normalize_governance_subjects

# ============================================================================
# Tests
# ============================================================================


def test_build_governance_intent_normalizes_transition_fields() -> None:
    intent = build_governance_intent(
        stage='COMMIT',
        subject_ids='repo.kernel, repo.kernel',
        requested_verbs=['Resolve', 'Verify', 'Resolve'],
        reuse_decision='Extract',
        inscription_refs=[' docs/README.md ', 'docs/README.md'],
    )

    assert intent.intent_id == 'governance.intent.commit.repo.kernel'
    assert intent.stage == 'commit'
    assert intent.subject_ids == ('repo.kernel',)
    assert intent.requested_verbs == ('resolve', 'verify')
    assert intent.reuse_decision == 'extract'
    assert intent.inscription_refs == ('docs/README.md',)


def test_normalize_governance_subjects_reads_mapping_aliases() -> None:
    subjects = normalize_governance_subjects(
        [
            {
                'id': 'repo.kernel',
                'owner': 'system/tao.md',
                'contract_ids': 'adr-039, adr-041',
                'proof_set_ids': ['governance-check'],
            }
        ]
    )

    assert len(subjects) == 1
    assert subjects[0].subject_id == 'repo.kernel'
    assert subjects[0].owner_surface == 'system/tao.md'
    assert subjects[0].contract_ids == ('adr-039', 'adr-041')
    assert subjects[0].proof_set_ids == ('governance-check',)


def test_build_governance_plan_projects_transition_contract() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        requested_verbs=['resolve', 'verify'],
        reuse_decision='extract',
        inscription_refs=['packages/demo.py'],
    )
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        contract_ids=['adr-039'],
        proof_set_ids=['kernel-governance'],
    )

    plan = build_governance_plan(intent, [subject], proof_set_ids=['docs-check'])

    assert plan.proof_set_ids == ('docs-check', 'kernel-governance')
    assert plan.transition_contract.to_dict() == {
        'id': 'transition.commit.repo.kernel',
        'stage': 'commit',
        'subject_ids': ['repo.kernel'],
        'contract_ids': ['adr-039'],
        'owner_surfaces': ['system/tao.md'],
        'proof_set_ids': ['docs-check', 'kernel-governance'],
        'reuse_decision': 'extract',
        'reuse_decision_source': 'governance-effect',
        'compaction_required': True,
        'verbs': ['resolve', 'verify'],
        'inscription_refs': ['packages/demo.py'],
    }


def test_build_governance_error_normalizes_subject_ids_and_details() -> None:
    error = build_governance_error(
        ' governance.failure ',
        ' failed ',
        stage='VERIFY',
        subject_ids='repo.kernel, repo.kernel',
        details={'reason': 'no proof'},
    )

    assert error.code == 'governance.failure'
    assert error.message == 'failed'
    assert error.stage == 'verify'
    assert error.subject_ids == ('repo.kernel',)
    assert error.details.to_dict() == {'reason': 'no proof'}
