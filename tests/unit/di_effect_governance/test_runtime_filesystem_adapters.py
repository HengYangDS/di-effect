"""Tests for filesystem governance runtime adapters."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path

from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run
from di_effect_governance.kernel.adapters.filesystem.chronicle import FilesystemChroniclePublisher
from di_effect_governance.kernel.adapters.filesystem.evidence import FilesystemEvidencePublisher
from di_effect_governance.kernel.adapters.filesystem.projection import FilesystemProjectionPublisher
from di_effect_governance.kernel.adapters.filesystem.proof import CommandProofRunner
from di_effect_governance.kernel.adapters.filesystem.state import FilesystemStateScanner
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.effects import GovernanceEffectEnv
from di_effect_governance.kernel.runtime import GovernanceTransitionRuntime

# ============================================================================
# Tests
# ============================================================================


def test_filesystem_state_scanner_writes_bounded_snapshot(tmp_path: Path) -> None:
    source_dir = tmp_path / 'src'
    source_dir.mkdir()
    source_file = source_dir / 'model.py'
    source_file.write_text('VALUE = 1\n', encoding='utf-8')
    plan = build_transition_plan(
        plan_id='plan.demo',
        transition_contract={'subject_ids': ['project.model']},
        mode='observe',
    )
    scanner = FilesystemStateScanner(
        tmp_path,
        sink_ref='state',
        source_refs=['src'],
    )

    ref = scanner.scan_state(plan)

    payload = json.loads(Path(ref).read_text(encoding='utf-8'))
    assert Path(ref).parent == tmp_path / 'state'
    assert payload['schema_version'] == 'di-effect.governance.filesystem.state.v1'
    assert payload['plan_id'] == 'plan.demo'
    assert payload['source_refs'] == ['src']
    assert payload['file_count'] == 1
    assert payload['files'][0]['path'] == 'src/model.py'
    assert len(payload['files'][0]['sha256']) == 64


def test_command_proof_runner_writes_command_result(tmp_path: Path) -> None:
    command = '{} -c "print(123)"'.format(sys.executable)
    plan = build_transition_plan(
        plan_id='plan.demo',
        transition_contract={'subject_ids': ['project.model']},
        mode='observe',
    )
    evidence = build_evidence_bundle(transition_id='transition.demo')
    runner = CommandProofRunner(
        tmp_path,
        sink_ref='proofs',
        commands=[command],
    )

    result = runner.run_proofs(plan, evidence)

    assert result.is_success()
    ref = Path(result.unwrap()[0])
    payload = json.loads(ref.read_text(encoding='utf-8'))
    assert ref.parent == tmp_path / 'proofs'
    assert payload['schema_version'] == 'di-effect.governance.filesystem.proof-command.v1'
    assert payload['command'] == command
    assert payload['returncode'] == 0
    assert payload['stdout'] == '123'


def test_command_proof_runner_returns_governance_error_on_failure(tmp_path: Path) -> None:
    command = '{} -c "import sys; sys.exit(7)"'.format(sys.executable)
    plan = build_transition_plan(
        plan_id='plan.demo',
        transition_contract={'subject_ids': ['project.model']},
        mode='observe',
    )
    evidence = build_evidence_bundle(transition_id='transition.demo')
    runner = CommandProofRunner(tmp_path, commands=[command])

    result = runner.run_proofs(plan, evidence)

    assert result.is_failure()
    assert result.error.code == 'governance.proof_command_failed'
    assert result.error.stage == 'prove'
    assert result.error.details.to_dict()['returncode'] == 7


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
    assert payload['schema_version'] == 'di-effect.governance.filesystem.evidence-bundle.v1'
    assert payload['bundle_id'] == evidence.bundle_id
    assert payload['transition_id'] == 'transition.demo'
    assert payload['proof_set_ids'] == ['unit']
    assert payload['artifact_refs'] == ['artifact://demo']
    assert payload['replay_commands'] == ['pytest']
    assert payload['metadata'] == {'source': 'unit'}


def test_filesystem_chronicle_publisher_writes_event_json(tmp_path: Path) -> None:
    publisher = FilesystemChroniclePublisher(tmp_path, sink_ref='chronicle')

    ref = publisher.publish_chronicle(
        {
            'event': 'governance.transition.observed',
            'transition_id': 'transition.demo',
        }
    )

    payload = json.loads(Path(ref).read_text(encoding='utf-8'))
    assert Path(ref).parent == tmp_path / 'chronicle'
    assert payload['schema_version'] == 'di-effect.governance.filesystem.chronicle-event.v1'
    assert payload['event'] == 'governance.transition.observed'
    assert payload['transition_id'] == 'transition.demo'


def test_filesystem_projection_publisher_writes_outcome_projection(tmp_path: Path) -> None:
    plan = build_transition_plan(
        plan_id='plan.demo',
        transition_contract={'subject_ids': ['project.model']},
        mode='observe',
        proof_set_ids=['unit'],
    )
    evidence = build_evidence_bundle(
        transition_id='transition.demo',
        evidence_refs=['evidence://demo'],
    )
    outcome = build_transition_outcome(
        run=build_transition_run(
            plan=plan,
            backend_refs=['runtime.demo'],
            evidence_bundle=evidence,
        ),
        evidence_bundle=evidence,
        chronicle_event={'event': 'governance.transition.observed'},
    )
    publisher = FilesystemProjectionPublisher(tmp_path, sink_ref='projections')

    ref = publisher.publish_projection(outcome)

    payload = json.loads(Path(ref).read_text(encoding='utf-8'))
    assert Path(ref).parent == tmp_path / 'projections'
    assert payload['schema_version'] == ('di-effect.governance.filesystem.outcome-projection.v1')
    assert payload['plan_id'] == 'plan.demo'
    assert payload['proof_set_ids'] == ['unit']
    assert payload['backend_refs'] == ['runtime.demo']
    assert payload['evidence_refs'] == ['evidence://demo']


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


def test_governance_runtime_can_publish_all_filesystem_runtime_refs(
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / 'src'
    source_dir.mkdir()
    (source_dir / 'model.py').write_text('VALUE = 1\n', encoding='utf-8')
    command = '{} -c "print(123)"'.format(sys.executable)
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='src',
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
            state_scanner=FilesystemStateScanner(tmp_path, source_refs=['src']),
            proof_runner=CommandProofRunner(tmp_path, commands=[command]),
            evidence_publisher=FilesystemEvidencePublisher(tmp_path),
            chronicle_publisher=FilesystemChroniclePublisher(tmp_path),
            projection_publisher=FilesystemProjectionPublisher(tmp_path),
        ),
    )

    result = runtime.run_intent(intent, mode='observe')

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.run.backend_refs == (
        'governance.runtime.planning',
        'mode.observe',
        'governance.adapter.scanner',
        'governance.adapter.proof',
        'governance.adapter.evidence',
        'governance.adapter.chronicle',
        'governance.adapter.projection',
    )
    assert len(outcome.evidence_bundle.evidence_refs) == 5
    for ref in outcome.evidence_bundle.evidence_refs:
        assert Path(ref).exists()
