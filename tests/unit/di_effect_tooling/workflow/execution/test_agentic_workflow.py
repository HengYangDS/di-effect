"""Tests for agentic-workflow runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.workflow.execution.agentic_workflow as agentic_workflow
import di_effect_tooling.workflow.execution.runtime.task_worktree as task_worktree_helpers
import di_effect_tooling.workflow.execution.support.summary as summary_kernel
from di_effect_contracts.repo.events.lease import LEASE_RELEASE_EVENT_TYPE
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider
from tests._factories import repository_root
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file
from tests._json import write_json_mapping_file
from tests._json import write_jsonl_documents_file
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Test Data
# ============================================================================

_AGENT_GUIDE_REQUIRED_READING = load_agent_guide_contract_policy().AGENT_GUIDE_REQUIRED_READING
GITLAB_PROFILE = mcp_profile_for_provider('gitlab')
CONTROL_PLANE_PROFILE = mcp_profile_for_provider('control_plane')
REPO_ROOT = repository_root()

# ============================================================================
# Private Helpers
# ============================================================================


def _workflow_context(**overrides: object) -> dict:
    payload = {
        'policy_profile': 'supervised',
        'mcp_profile': GITLAB_PROFILE,
        'work_provider': 'gitlab',
        'runtime_provider': 'control_plane',
        'runtime_provider_native': False,
        'runtime_provider_strategy': 'control_plane-fallback',
        'runtime_provider_forced_override': False,
        'work_provider_ready': True,
        'work_provider_control_plane': {
            'single_master_provider': 'gitlab',
            'adapter_only': False,
            'authoritative_provider': True,
            'allowed_in_current_mode': True,
            'control_plane_locked': True,
            'violations': [],
        },
        'enforce_mcp_gates': True,
        'mcp_gate_strict': True,
        'require_work_provider_ready': True,
        'enforce_single_master_lock': True,
        'allow_adapter_work_provider': False,
        'evidence_tag': 'wf-2',
    }
    payload.update(overrides)
    return payload


# ============================================================================
# Tests
# ============================================================================


def test_resolve_mcp_profile_uses_policy_default() -> None:
    assert agentic_workflow.resolve_mcp_profile(None, root=Path('/repo')) == CONTROL_PLANE_PROFILE


def test_resolve_mcp_profile_accepts_canonical_and_alias() -> None:
    assert agentic_workflow.resolve_mcp_profile('docs-memory', root=REPO_ROOT) == 'docs-memory'
    assert agentic_workflow.resolve_mcp_profile('agentic-core', root=REPO_ROOT) == 'default'


def test_resolve_agent_id_uses_backend_neutral_fallback() -> None:
    emitted = []

    class _DummyEvidence:
        evidence_dir = None

        def emit(self, line: str) -> None:
            emitted.append(line)

    agent_id = agentic_workflow.resolve_agent_id(
        TestNamespace(agent_id=None),
        _DummyEvidence(),
    )

    assert agent_id == 'agent-local'
    assert emitted == ['AGENT_ID not set; using agent-local.']


def test_resolve_work_provider_mismatch_with_profile() -> None:
    with pytest.raises(typer.BadParameter, match='work provider must match MCP profile'):
        agentic_workflow.resolve_work_provider(
            'gitlab',
            mcp_profile=CONTROL_PLANE_PROFILE,
            root=REPO_ROOT,
        )


def test_resolve_work_provider_matches_gitlab_profile() -> None:
    payload = agentic_workflow.resolve_work_provider(
        'gitlab',
        mcp_profile=GITLAB_PROFILE,
        root=REPO_ROOT,
    )
    assert payload['provider'] == 'gitlab'
    assert payload['profile_work_tracking_provider'] == 'gitlab'


def test_build_execution_env_reapplies_pythonpath_and_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        agentic_workflow,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': str(root / 'packages')},
    )

    env = agentic_workflow.build_execution_env(
        root=tmp_path,
        args=TestNamespace(control_plane_dir='C:/control-plane'),
        agent_id='agent-1',
        trace_id='trace-1',
        policy_profile='supervised',
        evidence_tag='wf-1',
        mcp_profile='default',
        work_provider='gitlab',
        runtime_provider='control_plane',
    )

    assert env['PYTHONPATH'] == str(tmp_path / 'packages')
    assert env['AGENT_ID'] == 'agent-1'
    assert env['CONTROL_PLANE_RUNTIME_DIR'] == 'C:/control-plane'
    assert env['DI_EFFECT_AGENTIC_TRACE_ID'] == 'trace-1'


def test_write_weekly_metrics_uses_events_and_steps(tmp_path: Path) -> None:
    now = datetime.now(UTC)
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    add_ts = (week_start + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
    done_ts = (week_start + timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'task_id': 'task-1',
                'recorded_at_utc': add_ts,
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': LEASE_RELEASE_EVENT_TYPE,
                'task_id': 'task-1',
                'status': 'done',
                'recorded_at_utc': done_ts,
            },
        ],
    )

    evidence = TestNamespace(evidence_dir=tmp_path / 'var' / 'evidence' / 'wf-1')
    evidence.evidence_dir.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        evidence.evidence_dir / 'assumptions.json',
        [{'revisit': True}, {'revisit': False}],
        indent=None,
        ensure_ascii=True,
    )
    step_results = [
        {'label': 'required-ok', 'required': True, 'exit_code': 0},
        {'label': 'required-fail', 'required': True, 'exit_code': 1},
        {'label': 'optional-fail', 'required': False, 'exit_code': 2},
    ]
    output = summary_kernel.write_weekly_metrics(
        evidence=evidence,
        root=tmp_path,
        started_at=add_ts,
        finished_at=done_ts,
        step_results=step_results,
        trace_id='trace-1',
        workflow_id='wf-1',
        policy_profile='supervised',
        runtime_provider='control_plane',
    )

    payload = load_json_mapping_file(Path(output))
    assert output == evidence.evidence_dir / 'weekly-metrics.json'
    assert payload['trace_id'] == 'trace-1'
    assert payload['workflow_id'] == 'wf-1'
    assert payload['throughput']['tasks_added'] == 1
    assert payload['throughput']['tasks_done'] == 1
    assert payload['throughput_window'] == {
        'available': True,
        'max_bytes': 500_000,
        'max_rows': 500,
        'path': 'var/system/chronicle.jsonl',
        'rows_sampled': 2,
        'source': 'chronicle_tail',
    }
    assert payload['gates']['required_steps'] == 2
    assert payload['gates']['required_failures'] == 1
    assert payload['feedback']['revisit_assumptions'] == 1


def test_write_weekly_metrics_streams_chronicle_counts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    chronicle_path.write_text('placeholder\n', encoding='utf-8')
    calls = []

    def _tail_jsonl(path: Path, **kwargs: object) -> list[dict[str, object]]:
        calls.append((path, dict(kwargs)))
        return [
            {'event_type': 'task.add'},
            {'event_type': LEASE_RELEASE_EVENT_TYPE, 'status': 'done'},
        ]

    monkeypatch.setattr(summary_kernel, 'tail_jsonl_mappings', _tail_jsonl)
    evidence = TestNamespace(evidence_dir=tmp_path / 'var' / 'evidence' / 'wf-stream')

    output = summary_kernel.write_weekly_metrics(
        evidence=evidence,
        root=tmp_path,
        started_at='2026-05-26T00:00:00Z',
        finished_at='2026-05-26T00:01:00Z',
        step_results=(),
        trace_id='trace-stream',
        workflow_id='wf-stream',
        policy_profile='supervised',
        runtime_provider='control_plane',
    )

    payload = load_json_mapping_file(Path(output))
    assert calls == [
        (
            chronicle_path,
            {
                'encoding': 'utf-8',
                'max_bytes': 500_000,
                'max_rows': 500,
                'skip_invalid': True,
            },
        )
    ]
    assert payload['throughput'] == {'tasks_added': 1, 'tasks_done': 1}
    assert payload['throughput_window']['rows_sampled'] == 2


def test_write_summary_includes_control_plane_payload(tmp_path: Path) -> None:
    evidence = TestNamespace(evidence_dir=tmp_path / 'var' / 'evidence' / 'wf-2')
    evidence.evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence.evidence_dir / 'workflow.log').write_text('ok\n', encoding='utf-8')
    output = summary_kernel.write_summary(
        evidence=evidence,
        started_at='2026-03-08T00:00:00Z',
        finished_at='2026-03-08T00:01:00Z',
        agent_id='agent-1',
        profile='standard',
        policy_mode='fast',
        test_mode='changed-fast',
        docs_mode='fast',
        workflow_id='wf-2',
        trace_id='trace-2',
        context=_workflow_context(),
        weekly_metrics_path=None,
        steps=[],
    )
    payload = load_json_mapping_file(output)
    assert output == evidence.evidence_dir / 'agentic-workflow-summary.json'
    assert payload['runtime_provider'] == 'control_plane'
    assert payload['runtime_provider_native'] is False
    assert payload['runtime_provider_forced_override'] is False
    assert payload['runtime_provider_strategy'] == 'control_plane-fallback'
    assert payload['required_reading'] == list(_AGENT_GUIDE_REQUIRED_READING)
    assert payload['evidence_refs'] == ['workflow.log']
    assert payload['next_steps'] == [
        'Review evidence bundle and complete integration or release handoff.'
    ]
    assert payload['work_provider_control_plane']['single_master_provider'] == 'gitlab'


def test_collect_summary_evidence_refs_excludes_summary_file(tmp_path: Path) -> None:
    evidence_dir = tmp_path / 'var' / 'evidence' / 'wf-3'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / 'workflow.log').write_text('ok\n', encoding='utf-8')
    write_json_mapping_file(evidence_dir / 'manifest.json', {}, indent=None)
    write_json_mapping_file(evidence_dir / 'agentic-workflow-summary.json', {}, indent=None)

    refs = summary_kernel.collect_summary_evidence_refs(
        evidence_dir,
        exclude=('agentic-workflow-summary.json',),
    )

    assert refs == ['manifest.json', 'workflow.log']


def test_build_summary_next_steps_uses_failures_and_revisit_assumptions(tmp_path: Path) -> None:
    evidence_dir = tmp_path / 'var' / 'evidence' / 'wf-4'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        evidence_dir / 'assumptions.json',
        [{'revisit': True}, {'revisit': False}],
        indent=None,
        ensure_ascii=True,
    )

    next_steps = summary_kernel.build_summary_next_steps(
        steps=[
            {'label': 'required-fail', 'required': True, 'exit_code': 2},
            {'label': 'optional-fail', 'required': False, 'exit_code': 3},
        ],
        evidence_dir=evidence_dir,
    )

    assert next_steps == [
        'Fix and rerun required workflow steps: required-fail.',
        'Review optional step failures and decide whether to remediate: optional-fail.',
        'Revisit 1 recorded assumptions before promoting the workflow output.',
    ]


def test_bootstrap_task_is_skipped_for_non_control_plane_runtime(tmp_path: Path) -> None:
    evidence_lines = []

    class _DummyEvidence:
        evidence_dir = None

        def emit(self, line: str) -> None:
            evidence_lines.append(line)

    args = TestNamespace(
        bootstrap_task_from_git=True,
        bootstrap_task_prefix='auto-agentic',
        bootstrap_task_title='Autogenerated agentic task',
        bootstrap_scope='agentic',
        bootstrap_type='chore',
        bootstrap_priority=2,
    )
    task_id = task_worktree_helpers._maybe_bootstrap_task(  # noqa: SLF001
        args,
        root=tmp_path,
        env={},
        evidence=_DummyEvidence(),
        runtime_provider='gitlab',
    )
    assert task_id is None
    assert any('skipped' in line for line in evidence_lines)


def test_maybe_bootstrap_task_uses_responsible_agent_id_flag(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    commands = []

    class _DummyEvidence:
        evidence_dir = None

        def emit(self, _line: str) -> None:
            return None

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        commands.append(list(command))
        return command_result()

    monkeypatch.setattr(
        task_worktree_helpers,
        'runtime_provider_capabilities',
        lambda provider: {'task_bootstrap_supported': provider == 'control_plane'},
    )
    monkeypatch.setattr(task_worktree_helpers, '_has_any_tasks', lambda **kwargs: False)
    monkeypatch.setattr(task_worktree_helpers, '_git_has_changes', lambda **kwargs: True)
    monkeypatch.setattr(task_worktree_helpers, 'run_command', _fake_run_command)

    args = TestNamespace(
        bootstrap_task_from_git=True,
        bootstrap_task_prefix='auto-agentic',
        bootstrap_task_title='Autogenerated agentic task',
        bootstrap_scope='agentic',
        bootstrap_type='chore',
        bootstrap_priority=2,
    )
    task_id = task_worktree_helpers._maybe_bootstrap_task(  # noqa: SLF001
        args,
        root=tmp_path,
        env={'AGENT_ID': 'agent-1'},
        evidence=_DummyEvidence(),
        runtime_provider='control_plane',
    )

    assert task_id
    assert '--responsible-agent-id' in commands[0]
    assert '--owner' not in commands[0]


def test_resolve_runtime_execution_root_bootstraps_primary_checkout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-task-1'

    class _DummyEvidence:
        evidence_dir = None

        def __init__(self) -> None:
            self.lines = []

        def emit(self, line: str) -> None:
            self.lines.append(line)

    evidence = _DummyEvidence()
    status = TestNamespace(primary_is_current=True)
    monkeypatch.setattr(
        task_worktree_helpers,
        'evaluate_primary_worktree_branch',
        lambda *args, **kwargs: status,
    )
    monkeypatch.setattr(
        task_worktree_helpers, '_maybe_bootstrap_task', lambda *args, **kwargs: 'task-1'
    )
    init_calls = []
    monkeypatch.setattr(
        task_worktree_helpers,
        'ensure_task_worktree',
        lambda *args, **kwargs: TestNamespace(
            created=True,
            reused_existing=False,
            worktree_path=linked,
        ),
    )
    monkeypatch.setattr(
        task_worktree_helpers,
        '_resolve_control_plane_task_branch',
        lambda *args, **kwargs: 'task/task-1',
    )
    monkeypatch.setattr(
        task_worktree_helpers,
        '_initialize_control_plane_runtime',
        lambda **kwargs: init_calls.append(kwargs),
    )

    execution_root = task_worktree_helpers._resolve_runtime_execution_root(  # noqa: SLF001
        TestNamespace(bootstrap_task_from_git=True),
        root=primary,
        env={'AGENT_ID': 'agent-1'},
        evidence=evidence,
        runtime_provider='control_plane',
    )

    assert execution_root == linked
    assert init_calls == [
        {
            'root': linked,
            'env': {'AGENT_ID': 'agent-1'},
            'evidence': evidence,
        }
    ]
    assert any('Created linked task worktree' in line for line in evidence.lines)


def test_has_any_tasks_returns_false_for_noop_without_runtime_probe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _should_not_run(**_kwargs: object) -> NoReturn:  # noqa: ANN003
        raise AssertionError('run_command should not be called for noop runtime')

    monkeypatch.setattr(task_worktree_helpers, 'run_command', _should_not_run)
    assert (
        task_worktree_helpers._has_any_tasks(  # noqa: SLF001
            root=tmp_path,
            env={},
            runtime_provider='noop',
        )
        is False
    )


def test_select_control_plane_task_id_uses_focus_json_lines(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls.append((list(command), dict(kwargs)))
        return command_result(stdout='\n'.join(['not-json', '{"task_id":"task-42"}']))

    monkeypatch.setattr(task_worktree_helpers, 'run_command', _fake_run_command)

    task_id = task_worktree_helpers._select_control_plane_task_id(  # noqa: SLF001
        root=tmp_path,
        env={'CONTROL_PLANE_RUNTIME_DIR': 'C:/control-plane'},
    )

    assert task_id == 'task-42'
    assert calls[0][0][-2:] == ['focus', '--json-lines']
    assert calls[0][1]['cwd'] == tmp_path
    assert calls[0][1]['env'] == {'CONTROL_PLANE_RUNTIME_DIR': 'C:/control-plane'}


def test_resolve_control_plane_task_branch_reads_shared_chronicle(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'task_id': 'task-1',
                'task_branch': 'demo-branch',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.update',
                'payload': {'task_id': 'task-1', 'task_branch': 'custom-branch'},
            },
        ],
    )

    branch = task_worktree_helpers._resolve_control_plane_task_branch(  # noqa: SLF001
        'task-1',
        root=tmp_path,
        env={},
    )

    assert branch == 'task/custom-branch'
