"""Tests for external project governance profile contracts."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.governance.external.composition import (
    build_external_governance_profile,
)
from di_effect_contracts.repo.governance.external.composition import (
    build_external_transition_profile,
)
from di_effect_contracts.repo.governance.external.evidence import build_evidence_sink
from di_effect_contracts.repo.governance.external.policy import build_policy_profile
from di_effect_contracts.repo.governance.external.project import build_project_profile
from di_effect_contracts.repo.governance.external.proof import build_proof_profile
from di_effect_contracts.repo.governance.external.subjects import build_subject_map

# ============================================================================
# Tests
# ============================================================================


def test_external_governance_profile_projects_to_transition_profile() -> None:
    project = build_project_profile(
        profile_id='quant-repo',
        repo_kind='python',
        root_refs=['/workspace/quant'],
        language_constraints=['py>=3.10'],
        command_surfaces=['uv run pytest'],
    )
    subjects = build_subject_map(
        subject_ids=['project.quant.data'],
        owner_refs=['team:data'],
        owner_surfaces=['src/quant/data'],
    )
    policy = build_policy_profile(
        mode='advise',
        allowed_interventions=['Observe', 'Advise'],
    )
    proof = build_proof_profile(
        proof_set_ids=['unit', 'lint'],
        commands=['uv run ruff check .', 'uv run pytest'],
        changed_scope_strategy='changed-files',
    )
    evidence_sink = build_evidence_sink(
        sink_id='local-json',
        kind='local',
        refs=['var/evidence'],
    )
    external_profile = build_external_governance_profile(
        project=project,
        subjects=subjects,
        policy=policy,
        proof=proof,
        evidence_sink=evidence_sink,
        metadata={'source': 'unit'},
    )

    transition_profile = build_external_transition_profile(external_profile)

    assert transition_profile.profile_id == 'quant-repo'
    assert transition_profile.rail == 'governance'
    assert transition_profile.mode == 'advise'
    assert transition_profile.root_refs == ('/workspace/quant',)
    assert transition_profile.subject_refs == ('project.quant.data',)
    assert transition_profile.proof_set_ids == ('unit', 'lint')
    assert transition_profile.command_refs == (
        'uv run pytest',
        'uv run ruff check .',
    )
    assert transition_profile.evidence_sink_refs == ('var/evidence',)
    assert transition_profile.allowed_interventions == ('observe', 'advise')
    assert transition_profile.metadata.to_dict()['external.owner_refs'] == ('team:data',)
    assert transition_profile.metadata.to_dict()['external.changed_scope_strategy'] == (
        'changed-files'
    )


def test_external_transition_profile_defaults_evidence_sink_ref_to_sink_id() -> None:
    external_profile = build_external_governance_profile(
        project=build_project_profile(profile_id='repo'),
        evidence_sink=build_evidence_sink(sink_id='ci-artifact', kind='ci'),
    )

    transition_profile = build_external_transition_profile(external_profile)

    assert transition_profile.evidence_sink_refs == ('ci-artifact',)
    assert transition_profile.metadata.to_dict()['external.evidence_sink_kind'] == 'ci'
