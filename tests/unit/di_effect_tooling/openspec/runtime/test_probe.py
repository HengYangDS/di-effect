"""Tests for OpenSpec toolchain probe runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.openspec.runtime.probe as module
from di_effect_tooling.process.commands.results.reporting import tail_text
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_tail_text_returns_last_n_lines() -> None:
    payload = '\n'.join(['line-1', 'line-2', 'line-3'])
    assert tail_text(payload, max_lines=2) == 'line-2\nline-3'


def test_infer_failure_category_recognizes_missing_tool() -> None:
    assert (
        module.infer_failure_category(
            exit_code=127,
            stdout='',
            stderr="'openspec' is not recognized as an internal or external command",
        )
        == 'tool_unavailable'
    )


def test_build_next_actions_aggregates_remediation() -> None:
    rows = [
        {'ok': False, 'remediation': ['action-a', 'action-b']},
        {'ok': False, 'remediation': ['action-b', 'action-c']},
        {'ok': True, 'remediation': ['unused']},
    ]
    assert module.build_next_actions(rows) == ['action-a', 'action-b', 'action-c']


def test_probe_commands_include_taxonomy_overview_check() -> None:
    commands = module.probe_commands()
    overview = next(row for row in commands if row['label'] == 'repo taxonomy overview check')
    assert overview['command'] == module.build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.taxonomy.check',
        '--help',
        python_executable=module.sys.executable,
    )


def test_probe_commands_include_routing_signals_generator() -> None:
    commands = module.probe_commands()
    routing = next(row for row in commands if row['label'] == 'repo routing signals generator')
    assert routing['command'] == module.build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.routing.signals',
        '--help',
        python_executable=module.sys.executable,
    )


def test_openspec_probe_command_candidates_use_shared_local_openspec_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'resolve_local_openspec_command', lambda: ['C:/tools/openspec.cmd'])
    monkeypatch.setattr(
        module,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: [
            'C:/tools/npx.cmd',
            '--yes',
            package,
        ],
    )

    assert module.openspec_probe_command_candidates() == [
        ['C:/tools/openspec.cmd', '--help'],
        ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec', '--help'],
    ]


def test_openspec_probe_command_candidates_keep_npx_fallbacks_when_local_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'resolve_local_openspec_command', lambda: None)
    monkeypatch.setattr(
        module,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: [
            'C:/tools/npx.cmd',
            '--yes',
            package,
        ],
    )

    assert module.openspec_probe_command_candidates() == [
        ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec', '--help']
    ]


def test_openspec_probe_command_candidates_drop_npx_fallback_when_optional_resolution_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'resolve_local_openspec_command', lambda: None)
    monkeypatch.setattr(
        module,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: None,
    )

    assert module.openspec_probe_command_candidates() == []


def test_collect_probe_report_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module,
        'probe_commands',
        lambda: [
            {'label': 'probe-a', 'required': True, 'command': ['a']},
            {'label': 'probe-b', 'required': False, 'command': ['b']},
        ],
    )

    def _fake_run_command(
        command: object,
        *,
        cwd: object,
        env: object,
        capture_output: object,
        check: object,
        timeout: object = None,
    ) -> object:
        _ = (cwd, env, capture_output, check, timeout)
        return command_result(stdout=f'ok: {command[0]}\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    payload = module.collect_probe_report(
        tmp_path,
        continue_on_failure=True,
        command_timeout_seconds=8,
    )

    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['steps'] == 2
    assert payload['summary']['required_failures'] == 0
    assert payload['summary']['optional_failures'] == 0
    assert payload['schema_version'] == 2
    assert payload['next_actions']
    assert payload['steps'][0]['failure_category'] == 'ok'


def test_collect_probe_report_fail_fast_stops_on_required_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        module,
        'probe_commands',
        lambda: [
            {'label': 'probe-a', 'required': True, 'command': ['a']},
            {'label': 'probe-b', 'required': True, 'command': ['b']},
        ],
    )
    calls = []

    def _fake_run_command(
        command: object,
        *,
        cwd: object,
        env: object,
        capture_output: object,
        check: object,
        timeout: object = None,
    ) -> object:
        _ = (cwd, env, capture_output, check, timeout)
        calls.append(list(command))
        return command_result(returncode=1, stderr='boom\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    payload = module.collect_probe_report(
        tmp_path,
        continue_on_failure=False,
        command_timeout_seconds=8,
    )

    assert calls == [['a']]
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['steps'] == 1
    assert payload['summary']['required_failures'] == 1
    assert payload['steps'][0]['failure_category'] == 'command_failed'
    assert payload['next_actions']


def test_collect_probe_report_accepts_configured_non_zero_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        module,
        'probe_commands',
        lambda: [
            {
                'label': 'probe-a',
                'required': True,
                'allowed_exit_codes': [0, 1],
                'command': ['a'],
            }
        ],
    )

    def _fake_run_command(
        command: object,
        *,
        cwd: object,
        env: object,
        capture_output: object,
        check: object,
        timeout: object = None,
    ) -> object:
        _ = (command, cwd, env, capture_output, check, timeout)
        return command_result(returncode=1, stdout='warn\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    payload = module.collect_probe_report(
        tmp_path,
        continue_on_failure=True,
        command_timeout_seconds=8,
    )

    assert payload['summary']['status'] == 'pass'
    assert payload['steps'][0]['exit_code'] == 1
    assert payload['steps'][0]['allowed_exit_codes'] == [0, 1]
    assert payload['steps'][0]['ok'] is True
