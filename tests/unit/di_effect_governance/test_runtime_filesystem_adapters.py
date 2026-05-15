"""Tests for filesystem governance runtime adapters."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_governance.kernel.adapters.filesystem import FilesystemEvidencePublisher
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.effects import GovernanceEffectEnv
from di_effect_governance.kernel.runtime import GovernanceTransitionRuntime

# ============================================================================
# Tests
# ============================================================================


def test_filesystem_evidence_publisher_writes_evidence_bundle_json(tmp_path: Path) -> None:
    evidence = build_evidence_bundle(
        transition_id='transition.demo',
        proof_set_ids=['unit'],
        artifact_refs=['artifact://demo'],
        replay_commands=['pytest'],
        summary='demo evidence',
        metadata={'source': 'unit'},
    )
    publisher = FilesystemEvidencePublisher(tmp_path, sink_ref='evidence')

    ref = publisher.publish_evidence(evidence)

    payload = json.loads(Path(ref).read_text(encoding='utf-8'))
    assert Path(ref).parent == tmp_path / 'evidence'
    assert payload['bundle_id'] == evidence.bundle_id
    assert payload['transition_id'] == 'transition.demo'
    assert payload['proof_set_ids'] == ['unit']
    assert payload['artifact_refs'] == ['artifact://demo']
    assert payload['replay_commands'] == ['pytest']
    assert payload['metadata'] == {'source': 'unit'}


def test_governance_runtime_can_publish_evidence_bundle_to_filesystem(
    tmp_path: Path,
) -> None:
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        runtime_adapters=GovernanceRuntimeAdapters(
            evidence_publisher=FilesystemEvidencePublisher(
                tmp_path,
                sink_ref='runtime-evidence',
            ),
        ),
    )

    result = runtime.run_intent(intent, mode='observe')

    assert result.is_success()
    outcome = result.unwrap()
    assert len(outcome.evidence_bundle.evidence_refs) == 1
    evidence_ref = Path(outcome.evidence_bundle.evidence_refs[0])
    assert evidence_ref.exists()
    assert evidence_ref.parent == tmp_path / 'runtime-evidence'
    assert 'governance.adapter.evidence' in outcome.run.backend_refs
    assert json.loads(evidence_ref.read_text(encoding='utf-8'))['transition_id'] == (
        outcome.evidence_bundle.transition_id
    )
