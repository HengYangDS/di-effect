"""Tests for scripts.run.run_spec_toolchain_probe."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_spec_toolchain_probe as module

# ============================================================================
# Tests
# ============================================================================


def test_tail_returns_last_n_lines():
    payload = '\n'.join(['line-1', 'line-2', 'line-3'])
    assert module._tail(payload, max_lines=2) == 'line-2\nline-3'  # noqa: SLF001


def test_infer_failure_category_recognizes_missing_tool():
    assert (
        module._infer_failure_category(  # noqa: SLF001
            exit_code=127,
            stdout='',
            stderr="'openspec' is not recognized as an internal or external command",
        )
        == 'tool_unavailable'
    )


def test_build_next_actions_aggregates_remediation():
    rows = [
        {
            'ok': False,
            'remediation': ['action-a', 'action-b'],
        },
        {
            'ok': False,
            'remediation': ['action-b', 'action-c'],
        },
        {
            'ok': True,
            'remediation': ['unused'],
        },
    ]
    assert module._build_next_actions(rows) == ['action-a', 'action-b', 'action-c']  # noqa: SLF001


def test_probe_commands_include_taxonomy_overview_check():
    commands = module._probe_commands()  # noqa: SLF001
    overview = next(row for row in commands if row['label'] == 'repo taxonomy overview check')
    assert overview['command'] == [
        module.sys.executable,
        '-m',
        'scripts.checks.check_openspec_taxonomy_overview',
        '--help',
    ]


def test_probe_commands_include_routing_signals_generator():
    commands = module._probe_commands()  # noqa: SLF001
    routing = next(row for row in commands if row['label'] == 'repo routing signals generator')
    assert routing['command'] == [
        module.sys.executable,
        '-m',
        'scripts.maintenance.generate_openspec_routing_signals',
        '--help',
    ]


def test_probe_commands_use_shared_local_openspec_resolution(monkeypatch):
    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        lambda: ['C:/tools/openspec.cmd'],
    )
    monkeypatch.setattr(
        module,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: [
            'C:/tools/npx.cmd',
            '--yes',
            package,
        ],
    )

    commands = module._probe_commands()  # noqa: SLF001
    openspec = next(row for row in commands if row['label'] == 'openspec')

    assert openspec['command_candidates'] == [
        ['C:/tools/openspec.cmd', '--help'],
        ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec', '--help'],
    ]


def test_probe_commands_keep_npx_fallbacks_when_local_openspec_missing(monkeypatch):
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

    commands = module._probe_commands()  # noqa: SLF001
    openspec = next(row for row in commands if row['label'] == 'openspec')

    assert openspec['command_candidates'] == [
        ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec', '--help']
    ]


def test_probe_commands_drop_npx_fallback_when_optional_resolution_missing(monkeypatch):
    monkeypatch.setattr(module, 'resolve_local_openspec_command', lambda: None)
    monkeypatch.setattr(
        module,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: None,
    )

    commands = module._probe_commands()  # noqa: SLF001
    openspec = next(row for row in commands if row['label'] == 'openspec')

    assert openspec['command_candidates'] == []


def test_run_writes_pass_report(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_probe_commands',
        lambda: [
            {'label': 'probe-a', 'required': True, 'command': ['a']},
            {'label': 'probe-b', 'required': False, 'command': ['b']},
        ],
    )

    def _fake_run_command(command, *, cwd, env, capture_output, check, timeout=None):  # noqa: ANN001
        _ = (cwd, env, capture_output, check, timeout)
        return SimpleNamespace(returncode=0, stdout='ok: {0}\n'.format(command[0]), stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        continue_on_failure=True,
        report_json='var/artifacts/openspec/spec_toolchain_probe.test.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / Path(args.report_json)
    payload = json.loads(report_path.read_text(encoding='utf-8'))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['steps'] == 2
    assert payload['summary']['required_failures'] == 0
    assert payload['summary']['optional_failures'] == 0
    assert payload['schema_version'] == 2
    assert payload['next_actions']
    assert payload['steps'][0]['failure_category'] == 'ok'


def test_run_fail_fast_stops_on_required_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_probe_commands',
        lambda: [
            {'label': 'probe-a', 'required': True, 'command': ['a']},
            {'label': 'probe-b', 'required': True, 'command': ['b']},
        ],
    )
    calls = []

    def _fake_run_command(command, *, cwd, env, capture_output, check, timeout=None):  # noqa: ANN001
        _ = (cwd, env, capture_output, check, timeout)
        calls.append(list(command))
        return SimpleNamespace(returncode=1, stdout='', stderr='boom\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        continue_on_failure=False,
        report_json='var/artifacts/openspec/spec_toolchain_probe.blocked.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / Path(args.report_json)
    payload = json.loads(report_path.read_text(encoding='utf-8'))

    assert exit_code == 1
    assert calls == [['a']]
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['steps'] == 1
    assert payload['summary']['required_failures'] == 1
    assert payload['steps'][0]['failure_category'] == 'command_failed'
    assert payload['next_actions']


def test_run_accepts_configured_non_zero_exit_code(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_probe_commands',
        lambda: [
            {
                'label': 'probe-a',
                'required': True,
                'allowed_exit_codes': [0, 1],
                'command': ['a'],
            }
        ],
    )

    def _fake_run_command(command, *, cwd, env, capture_output, check, timeout=None):  # noqa: ANN001
        _ = (command, cwd, env, capture_output, check, timeout)
        return SimpleNamespace(returncode=1, stdout='warn\n', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        continue_on_failure=True,
        report_json='var/artifacts/openspec/spec_toolchain_probe.allowed.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / Path(args.report_json)
    payload = json.loads(report_path.read_text(encoding='utf-8'))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['steps'][0]['exit_code'] == 1
    assert payload['steps'][0]['allowed_exit_codes'] == [0, 1]
    assert payload['steps'][0]['ok'] is True
