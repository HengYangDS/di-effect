"""Tests for transition runtime contracts."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_contracts.repo.transitions.runtime.artifacts import build_transition_artifact
from di_effect_contracts.repo.transitions.runtime.artifacts import coerce_transition_artifacts
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_mode,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_status,
)
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run

# ============================================================================
# Tests
# ============================================================================


def test_transition_artifact_derives_id_and_normalizes_refs() -> None:
    artifact = build_transition_artifact(
        kind=' IR ',
        subject_refs=[' repo.kernel ', 'repo.kernel'],
        source_refs='packages/demo.py, docs/demo.md',
        normalized_hash='sha256:abc',
        compiler_id=' compiler ',
        projection_refs=[' var/projection.json '],
        metadata={'role': 'compiled'},
    )

    assert artifact.artifact_id == 'artifact.ir.sha256:abc'
    assert artifact.kind == 'ir'
    assert artifact.subject_refs == ('repo.kernel',)
    assert artifact.source_refs == ('packages/demo.py', 'docs/demo.md')
    assert artifact.compiler_id == 'compiler'
    assert artifact.projection_refs == ('var/projection.json',)
    assert artifact.metadata.to_dict() == {'role': 'compiled'}


def test_transition_plan_derives_id_and_coerces_artifacts() -> None:
    plan = build_transition_plan(
        transition_contract={
            'stage': 'RUN',
            'subject_ids': ['repo.kernel'],
            'proof_set_ids': ['unit'],
        },
        mode='Advise',
        profile_id=' project.default ',
        pack_id=' governance ',
        artifacts=[
            {
                'kind': 'contract',
                'source_digest': 'digest1',
                'source_refs': ['openspec/change'],
            }
        ],
        proof_set_ids='unit, policy',
    )

    assert plan.plan_id == 'plan.transition.run.repo.kernel.advise'
    assert plan.mode == 'advise'
    assert plan.status == 'planned'
    assert plan.profile_id == 'project.default'
    assert plan.pack_id == 'governance'
    assert plan.transition_contract.to_dict() == {
        'stage': 'run',
        'subject_ids': ['repo.kernel'],
        'proof_set_ids': ['unit'],
    }
    assert plan.artifacts[0].artifact_id == 'artifact.contract.digest1'
    assert plan.proof_set_ids == ('unit', 'policy')


def test_transition_run_and_outcome_default_evidence_for_chronicle_projection() -> None:
    plan = build_transition_plan(
        transition_contract={'id': 'transition.plan.repo.kernel'},
        mode='observe',
    )
    evidence = build_evidence_bundle(
        transition_id='transition.plan.repo.kernel',
        proof_set_ids=['unit'],
        artifact_refs=['artifact.contract.digest1'],
        evidence_refs=['var/evidence/unit.json'],
        replay_commands=['./di-effect test run --fast tests/unit/demo.py'],
        summary='proof passed',
    )
    run = build_transition_run(
        plan=plan,
        status='succeeded',
        backend_refs=['pytest'],
        evidence_bundle=evidence,
        started_at='2026-05-15T00:00:00Z',
        finished_at='2026-05-15T00:00:01Z',
    )
    outcome = build_transition_outcome(
        run=run,
        status='succeeded',
        chronicle_event={'event': 'transition.accepted'},
        notes=' accepted ',
    )

    assert evidence.bundle_id == 'evidence.transition.plan.repo.kernel.unit'
    assert run.run_id == 'run.plan.transition.plan.repo.kernel.observe'
    assert run.backend_refs == ('pytest',)
    assert outcome.evidence_bundle == evidence
    assert outcome.chronicle_event.to_dict() == {'event': 'transition.accepted'}
    assert outcome.notes == 'accepted'


def test_transition_runtime_rejects_unknown_mode_and_status() -> None:
    with pytest.raises(ValueError, match='unsupported transition run mode'):
        normalize_transition_runtime_mode('mutate')

    with pytest.raises(ValueError, match='unsupported transition runtime status'):
        normalize_transition_runtime_status('done', default='planned')


def test_coerce_transition_artifacts_requires_sequence_or_artifact() -> None:
    assert coerce_transition_artifacts(None) == ()

    with pytest.raises(TypeError, match='transition artifacts must be a sequence'):
        coerce_transition_artifacts({'kind': 'contract'})
