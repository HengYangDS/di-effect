"""Tests for di_effect_tooling.repo.chronicle_runtime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import di_effect_tooling.repo.chronicle_runtime as chronicle
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from tests._json import write_jsonl_documents_file

# ============================================================================
# Helpers
# ============================================================================


def _sample_governance_plan() -> Dict[str, object]:
    return {
        'stage': 'commit',
        'mode': 'observe',
        'generated_at_utc': '2099-01-02T03:04:05Z',
        'paths': ['packages/demo.py'],
        'subjects': [{'id': 'repo.capability'}],
        'claims': [{'id': 'capability-landscape'}],
        'principles': [{'id': 'function-preservation'}],
        'proof_sets': [{'id': 'spec-deltas'}],
        'projections': [],
        'construction_sets': [],
        'pivots': [{'id': 'repo.capability'}],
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
            'claim_count': 1,
            'principle_count': 1,
            'proof_set_count': 1,
            'projection_count': 0,
            'construction_set_count': 0,
        },
    }


def _make_repo_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


def _make_linked_repo_checkout(root: Path, *, primary_root: Path, worktree_name: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    gitdir = primary_root / '.git' / 'worktrees' / worktree_name
    gitdir.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text(f'gitdir: {gitdir.as_posix()}\n', encoding='utf-8')
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


# ============================================================================
# Tests
# ============================================================================


def test_event_helpers_read_snake_case_fields_from_payload(tmp_path):
    _ = tmp_path
    row = {
        'type': 'kernel.chronicle',
        'generated_at_utc': '2099-01-02T03:04:05Z',
        'payload': {
            'type': 'task.move',
            'task_id': 'refactor-demo-1',
            'status': 'done',
        },
    }

    assert chronicle.event_task_id(row) == 'refactor-demo-1'
    assert chronicle.event_status(row) == 'done'
    assert chronicle.event_type(row) == 'task.move'
    assert chronicle.event_timestamp(row) == datetime(
        2099,
        1,
        2,
        3,
        4,
        5,
        tzinfo=timezone.utc,
    )


def test_resolve_chronicle_input_prefers_chronicle_fallback_when_config_missing(tmp_path):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
                'paths': ['scripts/run/run_tests.py'],
            }
        ],
    )

    resolution = chronicle.resolve_chronicle_input(
        root=tmp_path,
        configured_path=tmp_path / 'var' / 'custom' / 'chronicle_input.jsonl',
    )

    assert resolution['source'] == 'chronicle'
    assert resolution['fallback_used'] is True
    assert resolution['signal_status'] == 'not_requested'
    assert resolution['signal_match_count'] == 0
    assert resolution['path'] == chronicle_path


def test_resolve_chronicle_rows_reads_task_signal_from_chronicle(tmp_path):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
                'paths': ['scripts/run/run_tests.py'],
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'recorded_at_utc': '2099-01-02T00:00:00Z',
                'task_id': 'skill-opp-docs-1',
                'status': 'next',
            },
        ],
    )

    rows, resolution = chronicle.resolve_chronicle_rows(
        root=tmp_path,
        configured_path=chronicle_path,
        task_prefix='skill-opp-',
    )

    assert resolution['source'] == 'configured'
    assert resolution['fallback_used'] is False
    assert resolution['signal_status'] == 'matched'
    assert resolution['signal_match_count'] == 1
    assert resolution['path'] == chronicle_path
    assert len(rows) == 2
    assert rows[1] == {
        'type': 'kernel.chronicle',
        'entry_kind': 'transition',
        'event_type': 'task.add',
        'recorded_at_utc': '2099-01-02T00:00:00Z',
        'task_id': 'skill-opp-docs-1',
        'status': 'next',
    }


def test_chronicle_row_loaders_filter_kernel_and_transition_rows(tmp_path):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'plan',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'recorded_at_utc': '2099-01-02T00:00:00Z',
                'task_id': 'task-1',
            },
            {
                'type': 'task.update',
                'ts': '2099-01-03T00:00:00Z',
                'task_id': 'task-1',
            },
        ],
    )

    assert len(chronicle.load_chronicle_rows(chronicle_path)) == 3
    assert len(chronicle.load_kernel_chronicle_rows(chronicle_path)) == 2
    assert chronicle.load_transition_chronicle_rows(chronicle_path) == [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'event_type': 'task.add',
            'recorded_at_utc': '2099-01-02T00:00:00Z',
            'task_id': 'task-1',
        }
    ]


def test_load_runtime_chronicle_rows_filters_temporal_runtime_rows(tmp_path):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'workflow_id': 'wf-1',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'autonomy',
                'workflow_id': 'wf-2',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'payload': {'runtime': 'temporal'},
                'workflow_id': 'wf-3',
            },
        ],
    )

    assert chronicle.load_runtime_chronicle_rows(
        chronicle_path,
        runtime='temporal',
        max_rows=1,
    ) == [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'payload': {'runtime': 'temporal'},
            'workflow_id': 'wf-3',
        }
    ]


def test_resolve_runtime_fact_rows_prefers_chronicle_over_fallback(tmp_path):
    # Force primary root to tmp_path
    primary_root = tmp_path
    chronicle_path = chronicle.resolve_shared_chronicle_file(tmp_path, primary_root=primary_root)
    fallback_path = tmp_path / 'runtime_facts.jsonl'

    # Create directory explicitly
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)

    # Write chronicle data
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'workflow_id': 'wf-1',
            }
        ],
        ensure_parent=True,
    )

    # Write fallback data (different content)
    write_jsonl_documents_file(
        fallback_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'workflow_id': 'wf-fallback',
            }
        ],
        ensure_parent=True,
    )

    rows, resolution = chronicle.resolve_runtime_fact_rows(
        root=tmp_path,
        runtime='temporal',
        fallback_path=fallback_path,
        max_rows=20,
        fallback_loader=lambda path, _max_rows: chronicle.load_chronicle_rows(path),
        fallback_source='runtime_fact',
        primary_root=tmp_path,
    )

    assert resolution['source'] == 'chronicle'
    assert rows == [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'runtime': 'temporal',
            'workflow_id': 'wf-1',
        }
    ]
    assert resolution['source'] == 'chronicle'
    assert resolution['path'] == chronicle_path
    assert resolution['available'] is True
    assert resolution['fallback_used'] is False


def test_project_transition_chronicle_event_indexes_paths_and_actor():
    chronicle_row = chronicle.project_transition_chronicle_event(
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
                'inscription_refs': ['docs/adr/adr-001.md'],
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
        'docs/adr/adr-001.md',
    ]
    assert chronicle_row['paths'] == [
        'packages/core/a.py',
        'docs/adr/adr-001.md',
    ]


def test_normalize_transition_chronicle_event_restores_shared_event_shape():
    normalized = chronicle.normalize_transition_chronicle_event(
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


def test_normalize_transition_chronicle_event_derives_json_ref_from_legacy_handoff_fields():
    normalized = chronicle.normalize_transition_chronicle_event(
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'event_type': 'task.handoff',
            'recorded_at_utc': '2099-01-02T03:04:05Z',
            'task_id': 'task-1',
            'handoff_ref': 'agents/handoffs/task-1.md',
            'handoff_next_action': 'resume from chronicle legacy row',
            'handoff_updated': '2099-01-02T03:04:05Z',
        }
    )

    assert normalized is not None
    assert normalized['type'] == 'task.handoff'
    assert normalized['task_id'] == 'task-1'
    assert normalized['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert 'handoff_ref' not in normalized
    assert 'handoff_next_action' not in normalized
    assert 'handoff_updated' not in normalized
    assert normalized['transition_capsule'] == {
        'updated': '2099-01-02T03:04:05Z',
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
        'next_action': 'resume from chronicle legacy row',
        'rollback_hint': '',
        'blockers': [],
        'work_items': [],
        'in_progress': [],
        'spec_refs': [],
        'evidence_refs': [],
        'recovery_commands': ['resume from chronicle legacy row'],
    }


def test_resolve_shared_chronicle_file_prefers_primary_worktree(tmp_path):
    root = tmp_path / 'task-checkout'
    primary = tmp_path / 'primary-checkout'
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: .git/worktrees/task-checkout\n', encoding='utf-8')

    shared = chronicle.resolve_shared_chronicle_file(
        root,
        primary_worktree_resolver=lambda *args, **kwargs: SimpleNamespace(
            primary_worktree=SimpleNamespace(path=primary),
        ),
    )

    assert shared == primary / chronicle.CHRONICLE_JSONL_REL


def test_resolve_primary_worktree_root_uses_control_plane_state_kernel(tmp_path: Path) -> None:
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = chronicle.resolve_primary_worktree_root(linked_root)

    assert resolved == primary_root.resolve()


def test_project_plan_chronicle_event_projects_kernel_metadata_and_paths():
    chronicle_row = chronicle.project_plan_chronicle_event(
        _sample_governance_plan(),
        source='hook_pre_commit',
    )

    assert chronicle_row['type'] == 'kernel.chronicle'
    assert chronicle_row['entry_kind'] == 'plan'
    assert chronicle_row['recorded_at_utc'] == '2099-01-02T03:04:05Z'
    assert chronicle_row['generated_at_utc'] == '2099-01-02T03:04:05Z'
    assert chronicle_row['source'] == 'hook_pre_commit'
    assert chronicle_row['tao_ref'] == chronicle.CHRONICLE_TAO_REF
    assert chronicle_row['transition_ids'] == ['transition.commit.repo.capability']
    assert chronicle_row['transition_reuse_decisions'] == ['reuse']
    assert chronicle_row['transition_verbs'] == ['resolve', 'change', 'prove', 'verify']
    assert chronicle_row['subject_ids'] == ['repo.capability']
    assert chronicle_row['claim_ids'] == ['capability-landscape']
    assert chronicle_row['principle_ids'] == ['function-preservation']
    assert chronicle_row['proof_set_ids'] == ['spec-deltas']
    assert chronicle_row['measure_ids'] == ['spec-deltas']
    assert chronicle_row['inscription_refs'] == ['packages/demo.py']
    assert chronicle_row['paths'] == ['packages/demo.py']


def test_project_run_chronicle_event_uses_plan_summary_and_reason_detail():
    chronicle_row = chronicle.project_run_chronicle_event(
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
    assert chronicle_row['escape_distance'] == chronicle.CHRONICLE_FAILURE_ESCAPE_DISTANCE
    assert chronicle_row['transition_count'] == 1
    assert chronicle_row['claim_count'] == 1
    assert chronicle_row['proof_set_count'] == 1


def test_project_execution_chronicle_event_projects_runtime_execution_fact():
    chronicle_row = chronicle.project_execution_chronicle_event(
        runtime='temporal',
        source='temporal_worker',
        payload={
            'command': ['python', '-m', 'scripts.run.run_single_agent_orchestrator'],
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
    assert chronicle_row['command'] == 'python -m scripts.run.run_single_agent_orchestrator'
    assert chronicle_row['event_id'] == 'temporal:wf-1:run-1'
    assert chronicle_row['trace_id'] == 'wf-1'
    assert chronicle_row['returned_to_deep'] is True
    assert chronicle_row['escape_distance'] == chronicle.CHRONICLE_FAILURE_ESCAPE_DISTANCE
    assert chronicle_row['payload']['runtime'] == 'temporal'
    assert chronicle_row['payload']['command'] == [
        'python',
        '-m',
        'scripts.run.run_single_agent_orchestrator',
    ]
    assert chronicle_row['payload']['runtime_fact']['submitted'] is True
    assert 'stdout' not in chronicle_row['payload']
    assert 'stderr' not in chronicle_row['payload']


def test_project_proof_chronicle_event_overrides_measure_ids_and_command_ref():
    chronicle_row = chronicle.project_proof_chronicle_event(
        stage='commit',
        source='manual_cli',
        proof_set_id='spec-deltas',
        command='python -m scripts.run.run_tests --fast',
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
    assert chronicle_row['command'] == 'python -m scripts.run.run_tests --fast'
    assert chronicle_row['inscription_refs'] == ['python -m scripts.run.run_tests --fast']
    assert chronicle_row['judgment'] == 'success'
    assert chronicle_row['returned_to_deep'] is False
    assert chronicle_row['escape_distance'] == chronicle.CHRONICLE_SUCCESS_ESCAPE_DISTANCE
