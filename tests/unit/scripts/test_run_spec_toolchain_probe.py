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

    def _fake_run_command(command, *, cwd, env, capture_output, check):  # noqa: ANN001
        _ = (cwd, env, capture_output, check)
        return SimpleNamespace(returncode=0, stdout='ok: {0}\n'.format(command[0]), stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        continue_on_failure=True,
        report_json='var/artifacts/specs/spec_toolchain_probe.test.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / Path(args.report_json)
    payload = json.loads(report_path.read_text(encoding='utf-8'))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['steps'] == 2
    assert payload['summary']['required_failures'] == 0
    assert payload['summary']['optional_failures'] == 0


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

    def _fake_run_command(command, *, cwd, env, capture_output, check):  # noqa: ANN001
        _ = (cwd, env, capture_output, check)
        calls.append(list(command))
        return SimpleNamespace(returncode=1, stdout='', stderr='boom\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        continue_on_failure=False,
        report_json='var/artifacts/specs/spec_toolchain_probe.blocked.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / Path(args.report_json)
    payload = json.loads(report_path.read_text(encoding='utf-8'))

    assert exit_code == 1
    assert calls == [['a']]
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['steps'] == 1
    assert payload['summary']['required_failures'] == 1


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

    def _fake_run_command(command, *, cwd, env, capture_output, check):  # noqa: ANN001
        _ = (command, cwd, env, capture_output, check)
        return SimpleNamespace(returncode=1, stdout='warn\n', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        continue_on_failure=True,
        report_json='var/artifacts/specs/spec_toolchain_probe.allowed.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / Path(args.report_json)
    payload = json.loads(report_path.read_text(encoding='utf-8'))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['steps'][0]['exit_code'] == 1
    assert payload['steps'][0]['allowed_exit_codes'] == [0, 1]
    assert payload['steps'][0]['ok'] is True
