"""Tests for ``di_effect_tooling.docs.docos.rollout`` runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.docos.rollout.batches as rollout_batches
import di_effect_tooling.docs.docos.rollout.control as rollout_control
import di_effect_tooling.docs.docos.rollout.planning as rollout_planning
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_quality_check_command,
)
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests._factories import capture_run_local_prepared_command
from tests._namespace import TestNamespace
from tests._namespace import command_result
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_message_file_sink

# ============================================================================
# Private Helpers
# ============================================================================


def _context(
    *,
    root: Path,
    command_runner: object,
    mode: str = 'apply',
    emit: object = None,
    with_cleanup: bool = True,
    contracts_warn_only: bool = True,
    uniqueness_warn_only: bool = True,
    uniqueness_threshold: float = 0.95,
    quality_root: str = '.',
    contracts_strict_paths: object = None,
) -> object:
    """Build one rollout batch context for focused batch tests."""
    return rollout_batches.RolloutBatchContext(
        root=root,
        report_root=root / 'var' / 'reports' / 'docos',
        mode=mode,
        with_cleanup=with_cleanup,
        contracts_warn_only=contracts_warn_only,
        uniqueness_warn_only=uniqueness_warn_only,
        uniqueness_threshold=uniqueness_threshold,
        quality_root=quality_root,
        contracts_strict_paths=contracts_strict_paths or [],
        command_runner=command_runner,
        emit=emit or (lambda *_args, **_kwargs: None),
    )


# ============================================================================
# Tests
# ============================================================================


def test_plan_skips_writing_in_check_mode(tmp_path: Path) -> None:
    context = _context(
        root=tmp_path,
        mode='check',
        command_runner=lambda *_args, **_kwargs: command_result(),
    )
    note_path = tmp_path / 'changes' / '2026-03-03-docos-rollout.md'
    code = rollout_batches._run_plan(context)  # noqa: SLF001
    assert code == 0
    assert not note_path.exists()


def test_plan_keeps_existing_note(tmp_path: Path) -> None:
    note_path = tmp_path / 'changes' / '2026-03-03-docos-rollout.md'
    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text('existing\n', encoding='utf-8')
    context = _context(
        root=tmp_path,
        mode='apply',
        command_runner=lambda *_args, **_kwargs: command_result(),
    )
    code = rollout_batches._run_plan(context)  # noqa: SLF001
    assert code == 0
    assert note_path.read_text(encoding='utf-8') == 'existing\n'


def test_control_plane_uses_filesystem_source(tmp_path: Path) -> None:
    captured = {}

    def fake_run_command(command: object, *, cwd: object, env: object = None) -> object:  # noqa: ANN001
        captured['command'] = command
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})
        return command_result()

    context = _context(root=tmp_path, mode='check', command_runner=fake_run_command)
    code = rollout_batches._run_control_plane(context)  # noqa: SLF001
    assert code == 0
    assert captured['cwd'] == tmp_path
    assert captured['command'][:4] == ['di-effect', 'docs', 'sync', 'registry']
    assert '--source' in captured['command']
    source_idx = captured['command'].index('--source')
    assert captured['command'][source_idx + 1] == 'filesystem'
    assert '--prune' in captured['command']
    assert '--check' in captured['command']
    assert 'PYTHONPATH' in captured['env']


def test_baseline_uses_canonical_metrics_module(tmp_path: Path) -> None:
    captured = {}
    report_root = tmp_path / 'var' / 'reports' / 'docos'
    report_root.mkdir(parents=True, exist_ok=True)
    metrics_path = tmp_path / 'var' / 'artifacts' / 'docs' / 'metrics.json'
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text('{"score": 1}\n', encoding='utf-8')

    def fake_run_command(command: object, *, cwd: object, env: object = None) -> object:  # noqa: ANN001
        captured['command'] = command
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})
        return command_result()

    context = _context(root=tmp_path, mode='check', command_runner=fake_run_command)

    code = rollout_batches._run_baseline(context)  # noqa: SLF001

    assert code == 0
    assert captured['cwd'] == tmp_path
    assert captured['command'] == build_docs_quality_check_command('doc-metrics', '--json')
    assert 'PYTHONPATH' in captured['env']
    assert (report_root / 'baseline-metrics.json').read_text(encoding='utf-8') == '{"score": 1}\n'


def test_quality_runs_strict_contract_precheck(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = []

    def fake_run_command(command: object, *, cwd: object, env: object = None) -> object:  # noqa: ANN001
        captured.append((command, cwd))
        return command_result()

    context = _context(
        root=tmp_path,
        command_runner=fake_run_command,
        quality_root='.',
        contracts_warn_only=True,
        uniqueness_warn_only=True,
        uniqueness_threshold=0.95,
        contracts_strict_paths=['docs/planning/02'],
    )
    code = rollout_batches._run_quality(context)  # noqa: SLF001
    assert code == 0
    assert len(captured) == 10
    strict_contracts = captured[0][0]
    global_contracts = captured[1][0]
    uniqueness = captured[2][0]
    integrity_modules = [command for command, _cwd in captured[3:]]
    assert captured[0][1] == tmp_path
    contracts_command = build_docs_governance_check_command('contracts')
    assert strict_contracts[: len(contracts_command)] == contracts_command
    assert strict_contracts[strict_contracts.index('--root') + 1] == '.'
    assert 'docs/planning/02' in strict_contracts
    assert '--warn-only' not in strict_contracts
    assert global_contracts[: len(contracts_command)] == contracts_command
    assert global_contracts[global_contracts.index('--root') + 1] == '.'
    assert '--warn-only' in global_contracts
    uniqueness_command = build_docs_quality_check_command('doc-uniqueness')
    assert uniqueness[: len(uniqueness_command)] == uniqueness_command
    assert 'doc-uniqueness' in uniqueness
    assert uniqueness[uniqueness.index('--root') + 1] == '.'
    assert '--warn-only' in uniqueness
    path_guidance_command = build_docs_governance_check_command('path-guidance')
    assert any(
        command[: len(path_guidance_command)] == path_guidance_command
        for command in integrity_modules
    )


def test_quality_skips_strict_precheck_when_contracts_fail_mode(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = []

    def fake_run_command(command: object, *, cwd: object, env: object = None) -> object:  # noqa: ANN001
        captured.append((command, cwd))
        return command_result()

    context = _context(
        root=tmp_path,
        command_runner=fake_run_command,
        quality_root='.',
        contracts_warn_only=False,
        uniqueness_warn_only=True,
        uniqueness_threshold=0.95,
        contracts_strict_paths=['docs/planning/02'],
    )
    code = rollout_batches._run_quality(context)  # noqa: SLF001
    assert code == 0
    assert len(captured) == 9
    global_contracts = captured[0][0]
    integrity_modules = [command for command, _cwd in captured[2:]]
    contracts_command = build_docs_governance_check_command('contracts')
    assert global_contracts[: len(contracts_command)] == contracts_command
    assert global_contracts[global_contracts.index('--root') + 1] == '.'
    assert '--warn-only' not in global_contracts
    path_guidance_command = build_docs_governance_check_command('path-guidance')
    assert any(
        command[: len(path_guidance_command)] == path_guidance_command
        for command in integrity_modules
    )


def test_run_docos_rollout_lists_batches_without_running_commands(tmp_path: Path) -> None:
    messages, emit = capture_message_file_sink()

    args = TestNamespace(
        mode='list',
        from_batch='baseline',
        to_batch='cleanup',
        defaults='.config/tooling/docs/docos_defaults.toml',
        with_cleanup=True,
        fail_fast=True,
        report_root='var/reports/docos',
        contracts_warn_only=True,
        uniqueness_warn_only=True,
        uniqueness_threshold=0.95,
        quality_root='.',
        contracts_strict_paths=[],
    )

    exit_code = rollout_control.run_docos_rollout(
        args,
        root=tmp_path,
        emit=emit,
        command_runner=lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('commands should not run in list mode')
        ),
    )

    assert exit_code == 0
    assert [message for message, _file in messages] == list(rollout_planning.DOCOS_DEFAULT_BATCHES)


def test_run_docos_rollout_stops_after_first_failure_when_fail_fast(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages, emit = capture_message_file_sink()
    statuses = []

    args = TestNamespace(
        mode='apply',
        from_batch='baseline',
        to_batch='plan',
        defaults='.config/tooling/docs/docos_defaults.toml',
        with_cleanup=True,
        fail_fast=True,
        report_root='var/reports/docos',
        contracts_warn_only=True,
        uniqueness_warn_only=True,
        uniqueness_threshold=0.95,
        quality_root='.',
        contracts_strict_paths=[],
    )

    def _baseline(_context: object) -> int:  # noqa: ANN001
        statuses.append('baseline')
        return 1

    def _plan(_context: object) -> int:  # noqa: ANN001
        statuses.append('plan')
        return 0

    monkeypatch.setattr(
        rollout_control.rollout_batches,
        'build_batch_handlers',
        lambda: {'baseline': _baseline, 'plan': _plan},
    )

    exit_code = rollout_control.run_docos_rollout(
        args,
        root=tmp_path,
        emit=emit,
        command_runner=lambda *_args, **_kwargs: command_result(),
    )

    assert exit_code == 1
    assert statuses == ['baseline']
    assert (tmp_path / 'var' / 'reports' / 'docos' / 'baseline.json').is_file()
    assert any(message == 'Batch failed: baseline' for message, _file in messages)


def test_command_dispatches_to_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    root = Path('/repo')

    monkeypatch.setattr(rollout_control, 'repo_root', lambda: root)
    monkeypatch.setattr(
        rollout_control,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured),
    )

    code = rollout_control.command(
        ctx=TestNamespace(args=[]),
        mode='check',
        from_batch='baseline',
        to_batch='cleanup',
        defaults='.config/tooling/docs/docos_defaults.toml',
        non_interactive=True,
        with_cleanup=False,
        fail_fast=False,
        report_root='var/reports/docos',
        contracts_warn_only=False,
        uniqueness_warn_only=True,
        uniqueness_threshold=0.9,
        quality_root='docs',
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert code == 17
    assert captured['command_locals']['mode'] == 'check'
    assert captured['command_locals']['from_batch'] == 'baseline'
    assert captured['command_locals']['to_batch'] == 'cleanup'
    assert captured['command_locals']['contracts_strict_paths'] == []
    assert captured['kwargs']['runner'] is rollout_control.run_docos_rollout
    assert captured['kwargs']['runner_kwargs'] == {'root': root, 'emit': rollout_control.emit_line}
    assert captured['kwargs']['script_path'] == Path(rollout_control.__file__).resolve()


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, rollout_control)


def test_cli_help_renders_without_typer_context_errors() -> None:
    result = invoke_with_stable_terminal(CliRunner(), rollout_control.app, ['run', '--help'])

    assert result.exit_code == 0
    assert result.exception is None
    output = unwrapped_plain_output(result.output)
    assert 'Usage:' in output
    assert 'Run rollout batches.' in output
