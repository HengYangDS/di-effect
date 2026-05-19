"""Tests for external project governance runtime composition."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_contracts.repo.governance.external.composition import (
    build_external_governance_profile,
)
from di_effect_contracts.repo.governance.external.evidence import build_evidence_sink
from di_effect_contracts.repo.governance.external.policy import build_policy_profile
from di_effect_contracts.repo.governance.external.project import build_project_profile
from di_effect_contracts.repo.governance.external.proof import build_proof_profile
from di_effect_contracts.repo.governance.external.subjects import build_subject_map
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.external.runtime import build_external_governance_intent
from di_effect_governance.kernel.external.runtime import run_external_governance_profile

# ============================================================================
# Private Helpers
# ============================================================================


def _external_profile() -> object:
    return build_external_governance_profile(
        project=build_project_profile(
            profile_id='quant-repo',
            repo_kind='python',
            root_refs=['/workspace/quant'],
            command_surfaces=['uv run pytest'],
        ),
        subjects=build_subject_map(
            subject_ids=['project.quant.data', 'project.quant.model'],
            owner_surfaces=['src/quant/data', 'src/quant/model'],
        ),
        policy=build_policy_profile(mode='observe', allowed_interventions=['observe']),
        proof=build_proof_profile(
            proof_set_ids=['unit'],
            commands=['uv run pytest'],
            changed_scope_strategy='changed-files',
        ),
        evidence_sink=build_evidence_sink(sink_id='local-json', refs=['var/evidence']),
    )


class _ExternalStateScanner:
    def scan_state(self, plan: object) -> Mapping[str, object]:
        return {'refs': ['scan://quant-repo/changed-scope']}


class _ExternalAdviceProducer:
    def advise(self, plan: object, evidence_bundle: object) -> Mapping[str, object]:
        return {'ref': 'advice://quant-repo/review'}


class _ExternalEvidencePublisher:
    def publish_evidence(self, evidence_bundle: object) -> str:
        return 'evidence://quant-repo/governance'


# ============================================================================
# Tests
# ============================================================================


def test_build_external_governance_intent_uses_profile_subjects_and_roots() -> None:
    profile = _external_profile()

    intent = build_external_governance_intent(profile)

    assert intent.stage == 'govern'
    assert intent.subject_ids == ('project.quant.data', 'project.quant.model')
    assert intent.requested_verbs == ('resolve', 'verify')
    assert intent.reuse_decision == 'reuse'
    assert intent.inscription_refs == ('/workspace/quant',)
    assert intent.metadata.to_dict()['external.profile_id'] == 'quant-repo'


def test_run_external_governance_profile_builds_observe_outcome() -> None:
    profile = _external_profile()

    result = run_external_governance_profile(
        profile,
        mode='observe',
        contract_ids=['external-project-profile'],
    )

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.run.plan.mode == 'observe'
    assert outcome.run.plan.profile_id == 'quant-repo'
    assert outcome.run.plan.pack_id == 'governance'
    assert outcome.run.plan.transition_contract.to_dict()['subject_ids'] == [
        'project.quant.data',
        'project.quant.model',
    ]
    assert outcome.run.plan.transition_contract.to_dict()['owner_surfaces'] == [
        'src/quant/data',
        'src/quant/model',
    ]
    assert outcome.evidence_bundle.proof_set_ids == ('unit',)
    assert outcome.evidence_bundle.replay_commands == ('uv run pytest',)
    assert outcome.chronicle_event.to_dict()['event'] == 'governance.transition.observed'


def test_run_external_governance_profile_supports_subject_filter() -> None:
    profile = _external_profile()

    result = run_external_governance_profile(
        profile,
        subject_ids=['project.quant.model'],
        contract_ids=['external-project-profile'],
    )

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.run.plan.transition_contract.to_dict()['subject_ids'] == ['project.quant.model']
    assert outcome.run.plan.transition_contract.to_dict()['owner_surfaces'] == ['src/quant/model']


def test_run_external_governance_profile_accepts_optional_runtime_adapters() -> None:
    profile = _external_profile()

    result = run_external_governance_profile(
        profile,
        mode='observe',
        runtime_adapters=GovernanceRuntimeAdapters(
            state_scanner=_ExternalStateScanner(),
            advice_producer=_ExternalAdviceProducer(),
            evidence_publisher=_ExternalEvidencePublisher(),
        ),
    )

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.evidence_bundle.evidence_refs == (
        'scan://quant-repo/changed-scope',
        'advice://quant-repo/review',
        'evidence://quant-repo/governance',
    )
    assert outcome.run.backend_refs == (
        'governance.runtime.planning',
        'mode.observe',
        'governance.adapter.scanner',
        'governance.adapter.advice',
        'governance.adapter.evidence',
    )
    assert outcome.run.metadata.to_dict()['mutation.executed'] is False
    assert outcome.metadata.to_dict()['advice.refs'] == ('advice://quant-repo/review',)
