"""Tests for chronicle projection and normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.chronicle.envelopes as module
import di_effect_tooling.repo.chronicle.normalization as chronicle_normalization
from di_effect_contracts.repo.events.lease import LEASE_ACQUIRE_EVENT_TYPE

# ============================================================================
# Private Helpers
# ============================================================================


def _sample_governance_plan() -> dict[str, object]:
    return {
        'stage': 'commit',
        'mode': 'observe',
        'generated_at_utc': '2099-01-02T03:04:05Z',
        'paths': ['packages/demo.py'],
        'subjects': [{'id': 'repo.capability'}],
        'contracts': [{'id': 'capability-landscape'}],
        'principles': [{'id': 'function-preservation'}],
        'proof_sets': [{'id': 'spec-deltas'}],
        'projections': [],
        'construction_sets': [],
        'transitions': [
            {
                'id': 'transition.commit.repo.capability',
                'reuse_decision': 'reuse',
                'verbs': ['resolve', 'change', 'prove', 'verify'],
                'compaction_required': False,
            }
        ],
        'summary': {
            'path_count': 1,
            'transition_count': 1,
            'subject_count': 1,
            'contract_count': 1,
            'principle_count': 1,
            'proof_set_count': 1,
            'projection_count': 0,
            'construction_set_count': 0,
        },
    }


# ============================================================================
# Tests
# ============================================================================


def test_project_transition_chronicle_event_indexes_paths_and_actor() -> None:
    chronicle_row = module.project_transition_chronicle_event(
        {
            'type': 'task.update',
            'ts': '2099-01-02T03:04:05Z',
            'task_id': 'task-1',
            'actor': {'kind': 'agent', 'id': 'agent-1'},
            'payload': {
                'type': 'task.update',
                'task_id': 'task-1',
                'task_branch': 'task/task-1',
                'paths': ['packages/core/a.py'],
                'inscription_refs': ['docs/decisions/adr/adr-001.md'],
            },
        }
    )

    assert chronicle_row['type'] == 'kernel.chronicle'
    assert chronicle_row['entry_kind'] == 'transition'
    assert chronicle_row['event_type'] == 'task.update'
    assert chronicle_row['actor'] == {'kind': 'agent', 'id': 'agent-1'}
    assert chronicle_row['task_id'] == 'task-1'
    assert chronicle_row['task_branch'] == 'task/task-1'
    assert chronicle_row['inscription_refs'] == [
        'packages/core/a.py',
        'docs/decisions/adr/adr-001.md',
    ]
    assert chronicle_row['paths'] == [
        'packages/core/a.py',
        'docs/decisions/adr/adr-001.md',
    ]


def test_project_transition_chronicle_event_bounds_inscription_refs() -> None:
    refs = [f'packages/demo/{index}.py' for index in range(module.CHRONICLE_REF_PREVIEW_LIMIT + 5)]

    chronicle_row = module.project_transition_chronicle_event(
        {
            'type': 'task.update',
            'ts': '2099-01-02T03:04:05Z',
            'task_id': 'task-1',
            'payload': {
                'type': 'task.update',
                'task_id': 'task-1',
                'paths': refs,
            },
        }
    )

    assert chronicle_row['inscription_refs'] == refs[: module.CHRONICLE_REF_PREVIEW_LIMIT]
    assert chronicle_row['paths'] == refs[: module.CHRONICLE_REF_PREVIEW_LIMIT]
    assert chronicle_row['inscription_ref_count'] == len(refs)
    assert chronicle_row['inscription_refs_truncated'] is True
    assert chronicle_row['inscription_ref_preview_limit'] == module.CHRONICLE_REF_PREVIEW_LIMIT


def test_project_transition_chronicle_event_bounds_payload_reference_fields() -> None:
    refs = [f'packages/demo/{index}.py' for index in range(module.CHRONICLE_REF_PREVIEW_LIMIT + 5)]

    chronicle_row = module.project_transition_chronicle_event(
        {
            'type': 'task.update',
            'ts': '2099-01-02T03:04:05Z',
            'task_id': 'task-1',
            'payload': {
                'type': 'task.update',
                'task_id': 'task-1',
                'files': refs,
                'changed_files': refs,
                'final_changed_files': refs,
            },
        }
    )

    payload = chronicle_row['payload']
    assert isinstance(payload, dict)
    assert payload['files'] == refs[: module.CHRONICLE_REF_PREVIEW_LIMIT]
    assert payload['changed_files'] == refs[: module.CHRONICLE_REF_PREVIEW_LIMIT]
    assert payload['final_changed_files'] == refs[: module.CHRONICLE_REF_PREVIEW_LIMIT]
    assert payload['file_ref_count'] == len(refs)
    assert payload['changed_file_ref_count'] == len(refs)
    assert payload['final_changed_file_ref_count'] == len(refs)
    assert payload['files_truncated'] is True
    assert payload['changed_files_truncated'] is True
    assert payload['final_changed_files_truncated'] is True
    assert chronicle_row['inscription_ref_count'] == len(refs)


def test_project_transition_chronicle_event_normalizes_retired_claim_to_lease_acquire() -> None:
    chronicle_row = module.project_transition_chronicle_event(
        {
            'type': 'claim',
            'ts': '2099-01-02T03:04:05Z',
            'task_id': 'task-1',
            'payload': {
                'type': 'claim',
                'task_id': 'task-1',
            },
        }
    )

    assert chronicle_row['event_type'] == LEASE_ACQUIRE_EVENT_TYPE
    assert chronicle_row['payload']['type'] == LEASE_ACQUIRE_EVENT_TYPE
    assert chronicle_row['status'] == 'now'


def test_normalize_transition_chronicle_event_restores_shared_event_shape() -> None:
    normalized = chronicle_normalization.normalize_transition_chronicle_event(
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'event_type': 'task.add',
            'recorded_at_utc': '2099-01-02T03:04:05Z',
            'judgment': 'ok',
            'actor': {'kind': 'agent', 'id': 'agent-1'},
            'task_id': 'task-1',
            'payload': {
                'type': 'task.add',
                'task_id': 'task-1',
                'title': 'Task 1',
                'task_branch': 'task/task-1',
                'transition_ids': ['transition.commit.repo.kernel'],
            },
        }
    )

    assert normalized == {
        'type': 'task.add',
        'task_id': 'task-1',
        'title': 'Task 1',
        'task_branch': 'task/task-1',
        'transition_ids': ['transition.commit.repo.kernel'],
        'ts': '2099-01-02T03:04:05Z',
        'result': 'ok',
        'agent': 'agent-1',
        'actor': {'kind': 'agent', 'id': 'agent-1'},
        'payload': {
            'type': 'task.add',
            'task_id': 'task-1',
            'title': 'Task 1',
            'task_branch': 'task/task-1',
            'transition_ids': ['transition.commit.repo.kernel'],
        },
    }


def test_normalize_transition_chronicle_event_preserves_canonical_handoff_capsule() -> None:
    normalized = chronicle_normalization.normalize_transition_chronicle_event(
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'event_type': 'task.handoff',
            'recorded_at_utc': '2099-01-02T03:04:05Z',
            'task_id': 'task-1',
            'handoff_json_ref': 'control_plane/handoffs/task-1.json',
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 'task-1',
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'updated': '2099-01-02T03:04:05Z',
                'next_action': 'resume from capsule',
            },
        }
    )

    assert normalized is not None
    assert normalized['type'] == 'task.handoff'
    assert normalized['task_id'] == 'task-1'
    assert normalized['handoff_json_ref'] == 'control_plane/handoffs/task-1.json'
    assert normalized['transition_capsule'] == {
        'updated': '2099-01-02T03:04:05Z',
        'actor_id': '',
        'branch': '',
        'subject_kind': 'task',
        'subject_id': 'task-1',
        'status': '',
        'task_branch': '',
        'execution_id': 'exec-1',
        'execution_disposition': 'handoff',
        'checkout_root': '',
        'checkout_branch': '',
        'checkout_kind': '',
        'primary_root': '',
        'primary_expected_branch': '',
        'expected_checkout_root': '',
        'last_step': '',
        'next_action': 'resume from capsule',
        'rollback_hint': '',
        'owner_surface': '',
        'proof_closure': '',
        'integration_destination': '',
        'projection_policy': '',
        'rollback_boundary': '',
        'blockers': [],
        'work_items': [],
        'in_progress': [],
        'spec_refs': [],
        'evidence_refs': [],
        'recovery_commands': ['resume from capsule'],
        'file_manifest': [],
        'proof_commands': [],
        'closeout_commands': [],
    }


def test_normalize_transition_chronicle_event_keeps_only_canonical_payload_fields() -> None:
    normalized = chronicle_normalization.normalize_transition_chronicle_event(
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'event_type': 'task.handoff',
            'recorded_at_utc': '2099-01-02T03:04:05Z',
            'payload': {
                'type': 'task.handoff',
                'task_id': 'task-1',
                'handoff_json_ref': 'control_plane/handoffs/task-1.json',
                'transition_capsule': {
                    'subject_kind': 'task',
                    'subject_id': 'task-1',
                    'next_action': 'resume from payload capsule',
                },
            },
        }
    )

    assert normalized is not None
    assert normalized['handoff_json_ref'] == 'control_plane/handoffs/task-1.json'
    assert normalized['payload'] == {
        'type': 'task.handoff',
        'task_id': 'task-1',
        'handoff_json_ref': 'control_plane/handoffs/task-1.json',
        'transition_capsule': {
            'updated': '',
            'actor_id': '',
            'branch': '',
            'subject_kind': 'task',
            'subject_id': 'task-1',
            'status': '',
            'task_branch': '',
            'execution_id': '',
            'execution_disposition': '',
            'checkout_root': '',
            'checkout_branch': '',
            'checkout_kind': '',
            'primary_root': '',
            'primary_expected_branch': '',
            'expected_checkout_root': '',
            'last_step': '',
            'next_action': 'resume from payload capsule',
            'rollback_hint': '',
            'owner_surface': '',
            'proof_closure': '',
            'integration_destination': '',
            'projection_policy': '',
            'rollback_boundary': '',
            'blockers': [],
            'work_items': [],
            'in_progress': [],
            'spec_refs': [],
            'evidence_refs': [],
            'recovery_commands': ['resume from payload capsule'],
            'file_manifest': [],
            'proof_commands': [],
            'closeout_commands': [],
        },
    }


def test_project_plan_chronicle_event_projects_kernel_metadata_and_paths() -> None:
    chronicle_row = module.project_plan_chronicle_event(
        _sample_governance_plan(),
        source='pre_commit',
    )

    assert chronicle_row['type'] == 'kernel.chronicle'
    assert chronicle_row['entry_kind'] == 'plan'
    assert chronicle_row['recorded_at_utc'] == '2099-01-02T03:04:05Z'
    assert chronicle_row['generated_at_utc'] == '2099-01-02T03:04:05Z'
    assert chronicle_row['source'] == 'pre_commit'
    assert chronicle_row['tao_ref'] == module.CHRONICLE_TAO_REF
    assert chronicle_row['transition_ids'] == ['transition.commit.repo.capability']
    assert chronicle_row['transition_reuse_decisions'] == ['reuse']
    assert chronicle_row['transition_verbs'] == ['resolve', 'change', 'prove', 'verify']
    assert chronicle_row['subject_ids'] == ['repo.capability']
    assert chronicle_row['contract_ids'] == ['capability-landscape']
    assert chronicle_row['principle_ids'] == ['function-preservation']
    assert chronicle_row['proof_set_ids'] == ['spec-deltas']
    assert chronicle_row['measure_ids'] == ['spec-deltas']
    assert chronicle_row['inscription_refs'] == ['packages/demo.py']
    assert chronicle_row['paths'] == ['packages/demo.py']


def test_project_plan_chronicle_event_normalizes_transition_contract_rows() -> None:
    chronicle_row = module.project_plan_chronicle_event(
        {
            'stage': 'commit',
            'mode': 'observe',
            'generated_at_utc': '2099-01-02T03:04:05Z',
            'paths': ['packages/demo.py'],
            'subjects': [{'id': 'repo.kernel'}],
            'contracts': [{'id': 'kernel-assembly'}],
            'principles': [],
            'proof_sets': [{'id': 'kernel-fast'}],
            'projections': [],
            'construction_sets': [],
            'transitions': [
                {
                    'stage': 'COMMIT',
                    'subject_ids': ['repo.kernel', 'repo.kernel'],
                    'reuse_decision': 'Extract',
                    'verbs': ['Resolve', 'Verify', 'Resolve'],
                }
            ],
            'summary': {'transition_count': 1},
        },
        source='pre_commit',
    )

    assert chronicle_row['transition_ids'] == ['transition.commit.repo.kernel']
    assert chronicle_row['transition_reuse_decisions'] == ['extract']
    assert chronicle_row['transition_verbs'] == ['resolve', 'verify']
    assert chronicle_row['transitions'] == [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'subject_ids': ['repo.kernel'],
            'reuse_decision': 'extract',
            'compaction_required': True,
            'verbs': ['resolve', 'verify'],
        }
    ]


def test_project_run_chronicle_event_uses_plan_summary_and_reason_detail() -> None:
    chronicle_row = module.project_run_chronicle_event(
        stage='commit',
        source='manual_cli',
        mode='execute',
        judgment='failed',
        reason='proof_command_failed',
        plan=_sample_governance_plan(),
        detail='proof_set=spec-deltas',
    )

    assert chronicle_row['type'] == 'kernel.chronicle'
    assert chronicle_row['entry_kind'] == 'run'
    assert chronicle_row['source'] == 'manual_cli'
    assert chronicle_row['stage'] == 'commit'
    assert chronicle_row['mode'] == 'execute'
    assert chronicle_row['judgment'] == 'failed'
    assert chronicle_row['status'] == 'failed'
    assert chronicle_row['reason'] == 'proof_command_failed'
    assert chronicle_row['notes'] == 'reason=proof_command_failed; proof_set=spec-deltas'
    assert chronicle_row['inscription_refs'] == ['packages/demo.py']
    assert chronicle_row['returned_to_deep'] is True
    assert chronicle_row['escape_distance'] == module.CHRONICLE_FAILURE_ESCAPE_DISTANCE
    assert chronicle_row['transition_count'] == 1
    assert chronicle_row['contract_count'] == 1
    assert chronicle_row['proof_set_count'] == 1


def test_project_execution_chronicle_event_projects_runtime_execution_fact() -> None:
    chronicle_row = module.project_execution_chronicle_event(
        runtime='temporal',
        source='temporal_worker',
        payload={
            'command': ['di-effect', 'repo', 'autonomy', 'single-agent'],
            'job_name': 'learning-tune',
            'schedule_id': 'sched-1',
            'workflow_name': 'di-effect.learning-tune',
            'workflow_id': 'wf-1',
            'run_id': 'run-1',
            'namespace': 'di-effect',
            'task_queue': 'di-effect-command',
            'profile': 'local',
            'cycle_stage': 'verify',
            'verify_mode': 'full',
            'cycle_executor_mode': 'single-agent',
            'invocation_trigger': 'periodic',
            'invocation_reason': 'batched_signal_aggregation',
        },
        result={
            'status': 'failed',
            'judgment': 'failed',
            'reason': 'command_failed',
            'started_at': '2099-01-02T03:04:05Z',
            'finished_at': '2099-01-02T03:05:05Z',
            'exit_code': 2,
            'timed_out': False,
            'elapsed_seconds': 60.0,
            'activity_timeout_seconds': 120,
        },
        runtime_fact={
            'job_name': 'learning-tune',
            'schedule_id': 'sched-1',
            'workflow_name': 'di-effect.learning-tune',
            'workflow_id': 'wf-1',
            'run_id': 'run-1',
            'namespace': 'di-effect',
            'task_queue': 'di-effect-command',
            'source_status': 'scheduled_execution',
            'invocation_trigger': 'periodic',
            'invocation_reason': 'batched_signal_aggregation',
            'runtime_fact_submitted': True,
            'runtime_fact_submitted_at': '2099-01-02T03:04:05Z',
            'workflow_status': 'running',
        },
    )

    assert chronicle_row['type'] == 'kernel.chronicle'
    assert chronicle_row['entry_kind'] == 'run'
    assert chronicle_row['runtime'] == 'temporal'
    assert chronicle_row['source'] == 'temporal_worker'
    assert chronicle_row['stage'] == 'verify'
    assert chronicle_row['recorded_at_utc'] == '2099-01-02T03:04:05Z'
    assert chronicle_row['generated_at_utc'] == '2099-01-02T03:05:05Z'
    assert chronicle_row['judgment'] == 'failed'
    assert chronicle_row['reason'] == 'command_failed'
    assert chronicle_row['job_name'] == 'learning-tune'
    assert chronicle_row['workflow_id'] == 'wf-1'
    assert chronicle_row['run_id'] == 'run-1'
    assert chronicle_row['runtime_fact_submitted'] is True
    assert chronicle_row['workflow_status'] == 'running'
    assert chronicle_row['invocation_trigger'] == 'periodic'
    assert chronicle_row['invocation_reason'] == 'batched_signal_aggregation'
    assert chronicle_row['command'] == 'di-effect repo autonomy single-agent'
    assert chronicle_row['event_id'] == 'temporal:wf-1:run-1'
    assert chronicle_row['trace_id'] == 'wf-1'
    assert chronicle_row['returned_to_deep'] is True
    assert chronicle_row['escape_distance'] == module.CHRONICLE_FAILURE_ESCAPE_DISTANCE
    assert chronicle_row['payload']['runtime'] == 'temporal'
    assert chronicle_row['payload']['command'] == [
        'di-effect',
        'repo',
        'autonomy',
        'single-agent',
    ]
    assert chronicle_row['payload']['invocation_trigger'] == 'periodic'
    assert chronicle_row['payload']['invocation_reason'] == 'batched_signal_aggregation'
    assert chronicle_row['payload']['runtime_fact']['submitted'] is True
    assert chronicle_row['payload']['runtime_fact']['invocation_trigger'] == 'periodic'
    assert (
        chronicle_row['payload']['runtime_fact']['invocation_reason']
        == 'batched_signal_aggregation'
    )
    assert 'stdout' not in chronicle_row['payload']
    assert 'stderr' not in chronicle_row['payload']


def test_project_proof_chronicle_event_overrides_measure_ids_and_command_ref() -> None:
    chronicle_row = module.project_proof_chronicle_event(
        stage='commit',
        source='manual_cli',
        proof_set_id='spec-deltas',
        command='di-effect test run --fast',
        judgment='success',
        return_code=0,
        plan=_sample_governance_plan(),
    )

    assert chronicle_row['type'] == 'kernel.chronicle'
    assert chronicle_row['entry_kind'] == 'proof'
    assert chronicle_row['source'] == 'manual_cli'
    assert chronicle_row['stage'] == 'commit'
    assert chronicle_row['proof_set_id'] == 'spec-deltas'
    assert chronicle_row['proof_set_ids'] == ['spec-deltas']
    assert chronicle_row['measure_ids'] == ['spec-deltas']
    assert chronicle_row['command'] == 'di-effect test run --fast'
    assert chronicle_row['inscription_refs'] == ['di-effect test run --fast']
    assert chronicle_row['judgment'] == 'success'
    assert chronicle_row['returned_to_deep'] is False
    assert chronicle_row['escape_distance'] == module.CHRONICLE_SUCCESS_ESCAPE_DISTANCE
