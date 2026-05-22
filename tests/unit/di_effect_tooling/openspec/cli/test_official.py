"""Tests for the canonical OpenSpec official CLI passthrough."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import pytest

import di_effect_tooling.openspec.cli.official as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('args', [[], ['--help'], ['-h']])
def test_main_uses_local_help_without_external_resolution(
    args: Sequence[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def _fail_resolve_openspec_command(*, strict_powershell_host: object) -> object:
        raise AssertionError('local help must not resolve external OpenSpec')

    monkeypatch.setattr(module, 'resolve_openspec_command', _fail_resolve_openspec_command)

    code = module.main(args)
    captured = capsys.readouterr()

    assert code == 0
    assert 'di-effect repo openspec official [OFFICIAL_ARGS]' in captured.out
    assert 'di-effect repo openspec official help' in captured.out
    assert captured.err == ''


def test_main_forwards_args_and_returns_upstream_exit_code(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: ['openspec'],
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['command'] = list(command)
        calls['kwargs'] = kwargs
        return command_result(returncode=4, stderr='upstream failure\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    code = module.main(['status', '--change', 'demo', '--json'])
    captured = capsys.readouterr()

    assert code == 4
    assert calls['command'] == ['openspec', 'status', '--change', 'demo', '--json']
    assert calls['kwargs'] == {
        'cwd': tmp_path,
        'capture_output': True,
        'check': False,
    }
    assert captured.out == ''
    assert captured.err == 'upstream failure\n'


def test_main_runs_live_spec_diff_guard_after_successful_archive(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = []
    preserved = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: ['openspec'],
    )
    monkeypatch.setattr(
        module,
        'capture_live_spec_texts',
        lambda root: {'openspec/specs/demo/spec.md': 'before'},
    )
    monkeypatch.setattr(
        module,
        'read_active_change_delta_texts',
        lambda *, root, change_id: (f'delta:{change_id}',),
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls.append((list(command), kwargs))
        if len(calls) == 1:
            return command_result(returncode=0, stdout='archived\n')
        return command_result(returncode=3, stderr='live spec diff failed\n')

    def _fake_preserve(
        *,
        root: Path,
        before_texts: object,
        delta_texts: object,
    ) -> tuple[str, ...]:
        preserved['payload'] = (root, before_texts, delta_texts)
        return ('openspec/specs/demo/spec.md',)

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    monkeypatch.setattr(
        module,
        'preserve_archived_modified_requirement_scenarios',
        _fake_preserve,
    )

    code = module.main(['archive', 'demo', '--yes'])
    captured = capsys.readouterr()

    assert code == 3
    assert calls == [
        (
            ['openspec', 'archive', 'demo', '--yes'],
            {'cwd': tmp_path, 'capture_output': True, 'check': False},
        ),
        (
            ['di-effect', 'repo', 'openspec', 'check', 'live-spec-diff'],
            {'cwd': tmp_path, 'capture_output': True, 'check': False},
        ),
    ]
    assert preserved['payload'] == (
        tmp_path,
        {'openspec/specs/demo/spec.md': 'before'},
        ('delta:demo',),
    )
    assert captured.out == 'archived\n'
    assert captured.err == 'live spec diff failed\n'


def test_main_reports_resolution_error(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    def _fake_report_cli_error(
        message: object, *, exit_code: object = 1, hint: object = None, evidence: object = None
    ) -> object:  # noqa: ANN001,ARG001
        seen['payload'] = (message, exit_code)
        return exit_code

    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: (_ for _ in ()).throw(RuntimeError('OpenSpec missing')),
    )
    monkeypatch.setattr(module, 'report_cli_error', _fake_report_cli_error)

    code = module.main(['status'])

    assert code == 1
    assert seen['payload'] == ('OpenSpec missing', 1)
