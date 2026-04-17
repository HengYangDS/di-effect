"""Tests for scripts.run.run_agentic_workflow."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.workflow.control_plane_task_worktree as task_worktree_helpers
from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.runtime import typer
from scripts.run import run_agentic_workflow
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file
from tests._json import write_json_mapping_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_resolve_policy_profile_map():
    assert run_agentic_workflow._resolve_policy_profile('quick') == 'interactive'  # noqa: SLF001
    assert run_agentic_workflow._resolve_policy_profile('standard') == 'supervised'  # noqa: SLF001
    assert run_agentic_workflow._resolve_policy_profile('hardening') == 'unattended'  # noqa: SLF001
    assert run_agentic_workflow._resolve_policy_profile('unknown') == 'supervised'  # noqa: SLF001


def test_resolve_mcp_profile_requires_explicit_value():
    with pytest.raises(typer.BadParameter, match='--mcp-profile is required'):
        run_agentic_workflow._resolve_mcp_profile(None, root=Path('/repo'))  # noqa: SLF001


def test_resolve_mcp_profile_accepts_canonical_and_alias():
    root = Path(__file__).resolve().parents[3]
    assert run_agentic_workflow._resolve_mcp_profile('docs-memory', root=root) == 'docs-memory'  # noqa: SLF001
    assert run_agentic_workflow._resolve_mcp_profile('agentic-core', root=root) == 'default'  # noqa: SLF001


def test_export_workflow_context_env_sets_agentic_aliases():
    env = {}
    run_agentic_workflow._export_workflow_context_env(  # noqa: SLF001
        env=env,
        trace_id='trace_1',
        policy_profile='supervised',
        evidence_tag='evidence_1',
        mcp_profile='default',
        work_provider='youtrack',
        runtime_provider='noop',
    )
    assert env['DI_EFFECT_AGENTIC_TRACE_ID'] == 'trace_1'
    assert env['DI_EFFECT_AGENTIC_POLICY_PROFILE'] == 'supervised'
    assert env['DI_EFFECT_AGENTIC_EVIDENCE_TAG'] == 'evidence_1'
    assert env['DI_EFFECT_AGENTIC_MCP_PROFILE'] == 'default'
    assert env['DI_EFFECT_AGENTIC_WORK_PROVIDER'] == 'youtrack'
    assert env['DI_EFFECT_AGENTIC_RUNTIME_PROVIDER'] == 'noop'


def test_resolve_agent_id_uses_backend_neutral_fallback():
    emitted = []

    class _DummyEvidence:
        evidence_dir = None

        def emit(self, line: str) -> None:
            emitted.append(line)

    agent_id = run_agentic_workflow._resolve_agent_id(  # noqa: SLF001
        SimpleNamespace(agent_id=None),
        _DummyEvidence(),
    )

    assert agent_id == 'agent-local'
    assert emitted == ['AGENT_ID not set; using agent-local.']


def test_build_steps_includes_mcp_gates_when_enforced():
    args = SimpleNamespace(
        autopilot_interval=5,
        autopilot_cycles=1,
        autopilot_sync_files=True,
        git_config='',
        commit_plan=True,
        commit_execute=True,
        commit_push=False,
    )
    steps = run_agentic_workflow._build_steps(  # noqa: SLF001
        args,
        policy_mode='fast',
        test_mode='none',
        docs_mode='none',
        workflow_id='wf-1',
        runtime_provider='control_plane',
        mcp_profile='agentic-memory',
        work_provider='gitlab',
        require_work_provider_ready=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        enforce_mcp_gates=True,
        mcp_gate_strict=True,
    )
    labels = [str(step['label']) for step in steps]
    assert labels[0] == 'Work provider readiness'
    assert bool(steps[0]['required']) is True
    assert labels[1] == 'MCP gate (plan)'
    assert 'MCP gate (edit)' in labels
    assert 'MCP gate (validate)' in labels
    assert 'MCP gate (release)' in labels
    assert 'Runtime commit execute (control_plane)' in labels


def test_build_steps_skips_mcp_gates_when_disabled():
    args = SimpleNamespace(
        autopilot_interval=5,
        autopilot_cycles=1,
        autopilot_sync_files=True,
        git_config='',
        commit_plan=False,
        commit_execute=False,
        commit_push=False,
    )
    steps = run_agentic_workflow._build_steps(  # noqa: SLF001
        args,
        policy_mode='none',
        test_mode='none',
        docs_mode='none',
        workflow_id='wf-1',
        runtime_provider='control_plane',
        mcp_profile='agentic-memory',
        work_provider='gitlab',
        require_work_provider_ready=False,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        enforce_mcp_gates=False,
        mcp_gate_strict=False,
    )
    labels = [str(step['label']) for step in steps]
    assert labels[0] == 'Work provider readiness'
    assert bool(steps[0]['required']) is True
    assert all(not label.startswith('MCP gate') for label in labels)


def test_build_work_provider_command_require_ready():
    command = run_agentic_workflow._build_work_provider_command(  # noqa: SLF001
        provider='gitlab',
        require_ready=True,
        mcp_profile='agentic-team-gitlab',
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
    )
    assert command[:2] == [
        run_agentic_workflow.sys.executable,
        'scripts/run/run_work_tracking_provider.py',
    ]
    assert '--provider' in command
    assert 'gitlab' in command
    assert '--mcp-profile' in command
    assert 'agentic-team-gitlab' in command
    assert '--require-ready' in command
    assert '--enforce-single-master' in command
    assert '--disallow-adapter-mode' in command


def test_resolve_work_provider_mismatch_with_profile():
    root = Path(__file__).resolve().parents[3]
    with pytest.raises(typer.BadParameter, match='work provider must match MCP profile'):
        run_agentic_workflow._resolve_work_provider(  # noqa: SLF001
            'gitlab',
            mcp_profile='agentic-team',
            root=root,
        )


def test_resolve_work_provider_matches_gitlab_profile():
    root = Path(__file__).resolve().parents[3]
    payload = run_agentic_workflow._resolve_work_provider(  # noqa: SLF001
        'gitlab',
        mcp_profile='agentic-team-gitlab',
        root=root,
    )
    assert payload['provider'] == 'gitlab'
    assert payload['profile_work_tracking_provider'] == 'gitlab'


def test_resolve_runtime_provider_gitlab_native_when_not_overridden():
    resolved = run_agentic_workflow._resolve_runtime_provider('gitlab')  # noqa: SLF001
    assert resolved['runtime_provider'] == 'gitlab'
    assert resolved['native'] is True
    assert resolved['strategy'] == 'provider-native'
    assert resolved['forced_override'] is False


def test_resolve_runtime_provider_youtrack_is_native():
    resolved = run_agentic_workflow._resolve_runtime_provider('youtrack')  # noqa: SLF001
    assert resolved['runtime_provider'] == 'youtrack'
    assert resolved['native'] is True
    assert resolved['strategy'] == 'provider-native'
    assert resolved['forced_override'] is False


def test_resolve_runtime_provider_allows_explicit_override():
    resolved = run_agentic_workflow._resolve_runtime_provider(  # noqa: SLF001
        'gitlab',
        runtime_provider='control_plane',
    )
    assert resolved['runtime_provider'] == 'control_plane'
    assert resolved['native'] is False
    assert resolved['strategy'] == 'runtime-override'
    assert resolved['forced_override'] is True


def test_resolve_runtime_provider_rejects_unknown_override():
    with pytest.raises(ConfigError, match='Unsupported runtime provider'):
        run_agentic_workflow._resolve_runtime_provider(  # noqa: SLF001
            'gitlab',
            runtime_provider='unknown',
        )


def test_runtime_capabilities_for_gitlab_provider():
    caps = run_agentic_workflow._runtime_capabilities('gitlab')  # noqa: SLF001
    assert caps['runtime_provider'] == 'gitlab'
    assert caps['init_supported'] is True
    assert caps['execution_supported'] is True
    assert caps['commit_supported'] is True
    assert caps['task_bootstrap_supported'] is False
    assert caps['events_supported'] is False


def test_runtime_capabilities_for_youtrack_provider():
    caps = run_agentic_workflow._runtime_capabilities('youtrack')  # noqa: SLF001
    assert caps['runtime_provider'] == 'youtrack'
    assert caps['init_supported'] is True
    assert caps['execution_supported'] is True
    assert caps['commit_supported'] is True
    assert caps['task_bootstrap_supported'] is False
    assert caps['events_supported'] is False


def test_build_runtime_init_step_rejects_unsupported_runtime_provider():
    with pytest.raises(ConfigError, match='Unsupported runtime provider for init step'):
        run_agentic_workflow._build_runtime_init_step(runtime_provider='unknown')  # noqa: SLF001


def test_build_runtime_execution_steps_rejects_unsupported_runtime_provider():
    args = SimpleNamespace(
        autopilot_interval=5,
        autopilot_cycles=1,
        autopilot_sync_files=True,
        git_config='',
    )
    with pytest.raises(ConfigError, match='Unsupported runtime provider for execution steps'):
        run_agentic_workflow._build_runtime_execution_steps(  # noqa: SLF001
            args=args,
            workflow_id='wf-x',
            runtime_provider='unknown',
        )


def test_build_runtime_init_step_for_gitlab_provider():
    step = run_agentic_workflow._build_runtime_init_step(runtime_provider='gitlab')  # noqa: SLF001
    assert step['label'] == 'Runtime init (gitlab)'
    assert step['required'] is True
    command = list(step['command'])
    assert command[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_provider',
    ]
    assert '--provider' in command
    assert 'gitlab' in command
    assert '--json-output' in command


def test_build_runtime_execution_steps_for_gitlab_provider():
    args = SimpleNamespace(
        autopilot_interval=5,
        autopilot_cycles=1,
        autopilot_sync_files=True,
        git_config='',
        require_work_provider_ready=True,
    )
    steps = run_agentic_workflow._build_runtime_execution_steps(  # noqa: SLF001
        args=args,
        workflow_id='wf-x',
        runtime_provider='gitlab',
    )
    labels = [str(step['label']) for step in steps]
    assert labels == ['Runtime health check (gitlab)', 'Runtime autopilot (gitlab)']

    health = list(steps[0]['command'])
    assert health[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_provider',
    ]
    assert '--require-ready' in health

    autopilot = list(steps[1]['command'])
    assert autopilot[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.maintenance.sync_refactor_opportunity_tasks',
    ]
    assert '--work-provider' in autopilot
    assert 'gitlab' in autopilot


def test_build_runtime_init_step_for_youtrack_provider():
    step = run_agentic_workflow._build_runtime_init_step(runtime_provider='youtrack')  # noqa: SLF001
    assert step['label'] == 'Runtime init (youtrack)'
    assert step['required'] is True
    command = list(step['command'])
    assert command[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_provider',
    ]
    assert '--provider' in command
    assert 'youtrack' in command
    assert '--json-output' in command


def test_build_runtime_execution_steps_for_youtrack_provider():
    args = SimpleNamespace(
        autopilot_interval=5,
        autopilot_cycles=1,
        autopilot_sync_files=True,
        git_config='',
        require_work_provider_ready=True,
    )
    steps = run_agentic_workflow._build_runtime_execution_steps(  # noqa: SLF001
        args=args,
        workflow_id='wf-x',
        runtime_provider='youtrack',
    )
    labels = [str(step['label']) for step in steps]
    assert labels == ['Runtime health check (youtrack)', 'Runtime autopilot (youtrack)']

    health = list(steps[0]['command'])
    assert health[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_provider',
    ]
    assert '--require-ready' in health

    autopilot = list(steps[1]['command'])
    assert autopilot[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.maintenance.sync_refactor_opportunity_tasks',
    ]
    assert '--work-provider' in autopilot
    assert 'youtrack' in autopilot


def test_build_runtime_init_step_for_noop_provider():
    step = run_agentic_workflow._build_runtime_init_step(runtime_provider='noop')  # noqa: SLF001
    assert step['label'] == 'Runtime init (noop)'
    assert step['required'] is True
    command = list(step['command'])
    assert command[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_daily_reconcile',
    ]
    assert '--help' in command


def test_build_runtime_execution_steps_for_noop_provider():
    args = SimpleNamespace(
        autopilot_interval=5,
        autopilot_cycles=1,
        autopilot_sync_files=True,
        git_config='',
    )
    steps = run_agentic_workflow._build_runtime_execution_steps(  # noqa: SLF001
        args=args,
        workflow_id='wf-x',
        runtime_provider='noop',
    )
    labels = [str(step['label']) for step in steps]
    assert labels == ['Runtime health check (noop)', 'Runtime autopilot (noop)']
    for step in steps:
        command = list(step['command'])
        assert command[:3] == [
            run_agentic_workflow.sys.executable,
            '-m',
            'scripts.run.run_work_tracking_daily_reconcile',
        ]
        assert '--help' in command


def test_runtime_command_builder_missing_is_reported(monkeypatch):
    providers = run_agentic_workflow._RUNTIME_COMMAND_BUILDERS  # noqa: SLF001
    control_plane_builders = dict(providers['control_plane'])
    monkeypatch.setitem(
        providers,
        'control_plane',
        {
            'execution': control_plane_builders['execution'],
            'commit': control_plane_builders['commit'],
        },
    )
    with pytest.raises(ConfigError, match='Runtime init command builder missing'):
        run_agentic_workflow._build_runtime_init_step(runtime_provider='control_plane')  # noqa: SLF001


def test_build_commit_command_rejects_unsupported_runtime_provider():
    with pytest.raises(ConfigError, match='Unsupported runtime provider for commit command'):
        run_agentic_workflow._build_commit_command(  # noqa: SLF001
            plan=True,
            workflow_id='wf-x',
            git_config='',
            push=False,
            runtime_provider='unknown',
        )


def test_build_commit_command_for_gitlab_provider():
    command = run_agentic_workflow._build_commit_command(  # noqa: SLF001
        plan=True,
        workflow_id='wf-x',
        git_config='',
        push=False,
        runtime_provider='gitlab',
    )
    assert command[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_state_mirror',
    ]
    assert '--source-provider' in command
    assert 'gitlab' in command
    assert '--report-json' in command


def test_build_commit_command_for_youtrack_provider():
    command = run_agentic_workflow._build_commit_command(  # noqa: SLF001
        plan=True,
        workflow_id='wf-x',
        git_config='',
        push=False,
        runtime_provider='youtrack',
    )
    assert command[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_state_mirror',
    ]
    assert '--source-provider' in command
    assert 'youtrack' in command
    assert '--report-json' in command


def test_build_commit_command_for_noop_provider():
    command = run_agentic_workflow._build_commit_command(  # noqa: SLF001
        plan=True,
        workflow_id='wf-x',
        git_config='',
        push=False,
        runtime_provider='noop',
    )
    assert command[:3] == [
        run_agentic_workflow.sys.executable,
        '-m',
        'scripts.run.run_work_tracking_daily_reconcile',
    ]
    assert '--help' in command


def test_bootstrap_task_is_skipped_for_non_control_plane_runtime(tmp_path):
    evidence_lines = []

    class _DummyEvidence:
        evidence_dir = None

        def emit(self, line: str) -> None:
            evidence_lines.append(line)

    args = SimpleNamespace(
        bootstrap_task_from_git=True,
        bootstrap_task_prefix='auto-agentic',
        bootstrap_task_title='Autogenerated agentic task',
        bootstrap_scope='agentic',
        bootstrap_type='chore',
        bootstrap_priority=2,
    )
    task_id = run_agentic_workflow._maybe_bootstrap_task(  # noqa: SLF001
        args,
        root=tmp_path,
        env={},
        evidence=_DummyEvidence(),
        runtime_provider='gitlab',
    )
    assert task_id is None
    assert any('skipped' in line for line in evidence_lines)


def test_maybe_bootstrap_task_uses_responsible_agent_id_flag(monkeypatch, tmp_path):
    commands = []

    class _DummyEvidence:
        evidence_dir = None

        def emit(self, _line: str) -> None:
            return None

    def _fake_run_command(command, **kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(
        task_worktree_helpers,
        '_runtime_capabilities',
        lambda provider: {'task_bootstrap_supported': provider == 'control_plane'},
    )
    monkeypatch.setattr(task_worktree_helpers, '_has_any_tasks', lambda **kwargs: False)
    monkeypatch.setattr(task_worktree_helpers, '_git_has_changes', lambda **kwargs: True)
    monkeypatch.setattr(task_worktree_helpers, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        bootstrap_task_from_git=True,
        bootstrap_task_prefix='auto-agentic',
        bootstrap_task_title='Autogenerated agentic task',
        bootstrap_scope='agentic',
        bootstrap_type='chore',
        bootstrap_priority=2,
    )
    task_id = run_agentic_workflow._maybe_bootstrap_task(  # noqa: SLF001
        args,
        root=tmp_path,
        env={'AGENT_ID': 'agent-1'},
        evidence=_DummyEvidence(),
        runtime_provider='control_plane',
    )

    assert task_id
    assert '--responsible-agent-id' in commands[0]
    assert '--owner' not in commands[0]


def test_resolve_runtime_execution_root_bootstraps_primary_checkout(monkeypatch, tmp_path):
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-task-1'

    class _DummyEvidence:
        evidence_dir = None

        def __init__(self) -> None:
            self.lines = []

        def emit(self, line: str) -> None:
            self.lines.append(line)

    evidence = _DummyEvidence()
    status = SimpleNamespace(primary_is_current=True)
    monkeypatch.setattr(
        task_worktree_helpers,
        'evaluate_primary_worktree_branch',
        lambda *args, **kwargs: status,
    )
    monkeypatch.setattr(
        task_worktree_helpers, '_maybe_bootstrap_task', lambda *args, **kwargs: 'task-1'
    )
    monkeypatch.setattr(
        task_worktree_helpers,
        'ensure_task_worktree',
        lambda *args, **kwargs: SimpleNamespace(
            created=True,
            reused_existing=False,
            worktree_path=linked,
        ),
    )

    def _resolve_task_branch(task_id: str, **_kwargs) -> str:  # noqa: ANN003
        return 'task/{0}'.format(task_id)

    monkeypatch.setattr(
        task_worktree_helpers,
        '_resolve_control_plane_task_branch',
        _resolve_task_branch,
    )

    execution_root = run_agentic_workflow._resolve_runtime_execution_root(  # noqa: SLF001
        SimpleNamespace(bootstrap_task_from_git=True),
        root=primary,
        env={'AGENT_ID': 'agent-1'},
        evidence=evidence,
        runtime_provider='control_plane',
    )

    assert execution_root == linked
    assert any('Created linked task worktree' in line for line in evidence.lines)


def test_build_execution_env_reapplies_pythonpath_and_context(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_agentic_workflow,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': str(root / 'packages')},
    )

    env = run_agentic_workflow._build_execution_env(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(agents_dir='C:/agents'),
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
    assert env['AGENTS_DIR'] == 'C:/agents'
    assert env['DI_EFFECT_AGENTIC_TRACE_ID'] == 'trace-1'


def test_has_any_tasks_returns_false_for_noop_without_runtime_probe(monkeypatch, tmp_path):
    def _should_not_run(**_kwargs):  # noqa: ANN003
        raise AssertionError('run_command should not be called for noop runtime')

    monkeypatch.setattr(task_worktree_helpers, 'run_command', _should_not_run)
    assert (
        run_agentic_workflow._has_any_tasks(  # noqa: SLF001
            root=tmp_path,
            env={},
            runtime_provider='noop',
        )
        is False
    )


def test_select_control_plane_task_id_uses_focus_json_lines(monkeypatch, tmp_path):
    calls = []

    def _fake_run_command(command, **kwargs):  # noqa: ANN001
        calls.append((list(command), dict(kwargs)))
        return SimpleNamespace(
            returncode=0,
            stdout='\n'.join(['not-json', '{"task_id":"task-42"}']),
            stderr='',
        )

    monkeypatch.setattr(task_worktree_helpers, 'run_command', _fake_run_command)

    task_id = task_worktree_helpers._select_control_plane_task_id(  # noqa: SLF001
        root=tmp_path,
        env={'AGENTS_DIR': 'C:/agents'},
    )

    assert task_id == 'task-42'
    assert calls[0][0][-2:] == ['focus', '--json-lines']
    assert calls[0][1]['cwd'] == tmp_path
    assert calls[0][1]['env'] == {'AGENTS_DIR': 'C:/agents'}


def test_resolve_control_plane_task_branch_reads_shared_chronicle(monkeypatch, tmp_path):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True)
    monkeypatch.setattr(
        task_worktree_helpers, 'resolve_shared_chronicle_file', lambda _root: chronicle_path
    )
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


def test_write_weekly_metrics_uses_events_and_steps(monkeypatch, tmp_path):
    now = datetime.now(timezone.utc)
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    add_ts = (week_start + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
    done_ts = (week_start + timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    root = tmp_path
    chronicle_path = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        run_agentic_workflow, 'resolve_shared_chronicle_file', lambda _root: chronicle_path
    )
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
                'event_type': 'task.move',
                'task_id': 'task-1',
                'status': 'done',
                'recorded_at_utc': done_ts,
            },
        ],
    )

    evidence = SimpleNamespace(evidence_dir=root / 'var' / 'evidence' / 'wf-1')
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
    output = run_agentic_workflow._write_weekly_metrics(  # noqa: SLF001
        evidence=evidence,
        root=root,
        env={},
        started_at=add_ts,
        finished_at=done_ts,
        step_results=step_results,
        trace_id='trace-1',
        workflow_id='wf-1',
        policy_profile='supervised',
        runtime_provider='control_plane',
    )

    assert output == evidence.evidence_dir / 'weekly-metrics.json'
    payload = load_json_mapping_file(Path(output))
    assert payload['trace_id'] == 'trace-1'
    assert payload['workflow_id'] == 'wf-1'
    assert payload['throughput']['tasks_added'] == 1
    assert payload['throughput']['tasks_done'] == 1
    assert payload['lead_time_seconds']['count'] == 1
    assert payload['gates']['required_steps'] == 2
    assert payload['gates']['required_failures'] == 1
    assert payload['gates']['required_failure_rate'] == 0.5
    assert payload['gates']['all_failures'] == 2
    assert payload['feedback']['revisit_assumptions'] == 1
    chronicle = str(payload['sources']['chronicle'] or '').replace('\\', '/')
    assert chronicle == 'var/system/chronicle.jsonl'
    assert payload['window']['started_at'] == add_ts
    assert payload['window']['finished_at'] == done_ts


def test_build_docs_auto_optimize_command_for_fast_mode():
    command = run_agentic_workflow._build_docs_auto_optimize_command('fast')  # noqa: SLF001
    assert command is not None
    assert 'scripts.maintenance.auto_optimize_docs' in command
    assert '--apply' in command
    assert '--checks' in command
    assert '--fallback-full-scope' not in command


def test_build_docs_auto_optimize_command_for_full_mode():
    command = run_agentic_workflow._build_docs_auto_optimize_command('full')  # noqa: SLF001
    assert command is not None
    assert '--fallback-full-scope' in command


def test_write_summary_includes_control_plane_payload(tmp_path):
    evidence = SimpleNamespace(evidence_dir=tmp_path / 'var' / 'evidence' / 'wf-2')
    evidence.evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence.evidence_dir / 'workflow.log').write_text('ok\n', encoding='utf-8')
    output = run_agentic_workflow._write_summary(  # noqa: SLF001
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
        policy_profile='supervised',
        mcp_profile='agentic-team-gitlab',
        work_provider='gitlab',
        runtime_provider='control_plane',
        runtime_provider_native=False,
        runtime_provider_strategy='control_plane-fallback',
        runtime_provider_forced_override=False,
        work_provider_ready=True,
        work_provider_single_master='gitlab',
        work_provider_adapter_only=False,
        work_provider_authoritative=True,
        work_provider_allowed_in_current_mode=True,
        work_provider_control_plane_locked=True,
        work_provider_lock_violations=[],
        enforce_mcp_gates=True,
        mcp_gate_strict=True,
        require_work_provider_ready=True,
        enforce_single_master_lock=True,
        allow_adapter_work_provider=False,
        evidence_tag='wf-2',
        weekly_metrics_path=None,
        steps=[],
    )
    assert output == evidence.evidence_dir / 'agentic-workflow-summary.json'
    payload = load_json_mapping_file(output)
    assert payload['runtime_provider'] == 'control_plane'
    assert payload['runtime_provider_native'] is False
    assert payload['runtime_provider_forced_override'] is False
    assert payload['runtime_provider_strategy'] == 'control_plane-fallback'
    assert payload['enforce_mcp_gates'] is True
    assert payload['mcp_gate_strict'] is True
    assert payload['require_work_provider_ready'] is True
    assert payload['enforce_single_master_lock'] is True
    assert payload['allow_adapter_work_provider'] is False
    assert payload['required_reading'] == list(run_agentic_workflow.AGENT_GUIDE_REQUIRED_READING)
    assert payload['evidence_refs'] == ['workflow.log']
    assert payload['next_steps'] == [
        'Review evidence bundle and complete integration or release handoff.'
    ]
    assert payload['weekly_metrics'] is None
    assert payload['steps'] == []
    cp = payload['work_provider_control_plane']
    assert cp['single_master_provider'] == 'gitlab'
    assert cp['control_plane_locked'] is True
    assert cp['violations'] == []


def test_collect_summary_evidence_refs_excludes_summary_file(tmp_path):
    evidence_dir = tmp_path / 'var' / 'evidence' / 'wf-3'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / 'workflow.log').write_text('ok\n', encoding='utf-8')
    write_json_mapping_file(evidence_dir / 'manifest.json', {}, indent=None)
    write_json_mapping_file(evidence_dir / 'agentic-workflow-summary.json', {}, indent=None)

    refs = run_agentic_workflow._collect_summary_evidence_refs(  # noqa: SLF001
        evidence_dir,
        exclude=('agentic-workflow-summary.json',),
    )

    assert refs == ['manifest.json', 'workflow.log']


def test_build_summary_next_steps_uses_failures_and_revisit_assumptions(tmp_path):
    evidence_dir = tmp_path / 'var' / 'evidence' / 'wf-4'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        evidence_dir / 'assumptions.json',
        [{'revisit': True}, {'revisit': False}],
        indent=None,
        ensure_ascii=True,
    )

    next_steps = run_agentic_workflow._build_summary_next_steps(  # noqa: SLF001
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
