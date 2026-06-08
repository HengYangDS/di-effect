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


def test_main_normalizes_new_archive_markdown_before_live_spec_guard(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    guard_seen = {}
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    old_archive = archive_root / '2026-05-23-demo'
    old_archive.mkdir(parents=True)
    old_text = (
        'This existing archive line is intentionally very long and must not be normalized by a later '
        'archive invocation because it predates the current official archive command.\n'
    )
    (old_archive / 'README.md').write_text(old_text, encoding='utf-8')
    new_archive = archive_root / '2026-05-24-demo'
    new_text = (
        'This new archive line is intentionally very long and should be normalized before the '
        'repo-local live spec guard runs after the official archive succeeds.\n'
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: ['openspec'],
    )
    monkeypatch.setattr(module, 'capture_live_spec_texts', lambda root: {})
    monkeypatch.setattr(module, 'read_active_change_delta_texts', lambda *, root, change_id: ())
    monkeypatch.setattr(
        module,
        'preserve_archived_modified_requirement_scenarios',
        lambda *, root, before_texts, delta_texts: (),
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001,ARG001
        calls.append(list(command))
        if len(calls) == 1:
            new_archive.mkdir()
            (new_archive / 'README.md').write_text(new_text, encoding='utf-8')
            return command_result(returncode=0, stdout='archived\n')
        guard_seen['new_text'] = (new_archive / 'README.md').read_text(encoding='utf-8')
        guard_seen['old_text'] = (old_archive / 'README.md').read_text(encoding='utf-8')
        return command_result(returncode=0, stdout='guard passed\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    code = module.main(['archive', 'demo', '--yes'])

    assert code == 0
    assert calls == [
        ['openspec', 'archive', 'demo', '--yes'],
        ['di-effect', 'repo', 'openspec', 'check', 'live-spec-diff'],
    ]
    assert guard_seen['old_text'] == old_text
    assert guard_seen['new_text'] != new_text
    assert max(len(line) for line in guard_seen['new_text'].splitlines()) <= 100


def test_main_normalizes_new_archive_tasks_state_before_live_spec_guard(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    guard_seen = {}
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    old_archive = archive_root / '2026-05-23-demo'
    old_archive.mkdir(parents=True)
    old_tasks = '# Tasks: Old Demo\n\n## Status\n\n- State: active\n- Progress: 1/1 completed\n\n## Implementation\n\n- [x] Done\n'
    (old_archive / 'tasks.md').write_text(old_tasks, encoding='utf-8')
    new_archive = archive_root / '2026-05-24-demo'
    new_tasks = '# Tasks: New Demo\n\n## Status\n\n- State: active\n- Progress: 1/1 completed\n\n## Implementation\n\n- [x] Done\n'
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: ['openspec'],
    )
    monkeypatch.setattr(module, 'capture_live_spec_texts', lambda root: {})
    monkeypatch.setattr(module, 'read_active_change_delta_texts', lambda *, root, change_id: ())
    monkeypatch.setattr(
        module,
        'preserve_archived_modified_requirement_scenarios',
        lambda *, root, before_texts, delta_texts: (),
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001,ARG001
        calls.append(list(command))
        if len(calls) == 1:
            new_archive.mkdir()
            (new_archive / 'tasks.md').write_text(new_tasks, encoding='utf-8')
            return command_result(returncode=0, stdout='archived\n')
        guard_seen['new_tasks'] = (new_archive / 'tasks.md').read_text(encoding='utf-8')
        guard_seen['old_tasks'] = (old_archive / 'tasks.md').read_text(encoding='utf-8')
        return command_result(returncode=0, stdout='guard passed\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    code = module.main(['archive', 'demo', '--yes'])

    assert code == 0
    assert calls == [
        ['openspec', 'archive', 'demo', '--yes'],
        ['di-effect', 'repo', 'openspec', 'check', 'live-spec-diff'],
    ]
    assert guard_seen['old_tasks'] == old_tasks
    assert '- State: archived' in guard_seen['new_tasks']
    assert '- Progress: 1/1 completed' in guard_seen['new_tasks']


def test_main_normalizes_new_archive_directory_name_before_live_spec_guard(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    guard_seen = {}
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    old_archive = archive_root / '2026-05-23-old-demo-20260523'
    old_archive.mkdir(parents=True)
    new_archive = archive_root / '2026-05-24-demo-20260524-push-fix'
    canonical_new_archive = archive_root / '2026-05-24-demo-push-fix'
    new_tasks = '# Tasks: Demo\n\n## Status\n\n- State: active\n- Progress: 1/1 completed\n\n## Implementation\n\n- [x] Done\n'
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: ['openspec'],
    )
    monkeypatch.setattr(module, 'capture_live_spec_texts', lambda root: {})
    monkeypatch.setattr(module, 'read_active_change_delta_texts', lambda *, root, change_id: ())
    monkeypatch.setattr(
        module,
        'preserve_archived_modified_requirement_scenarios',
        lambda *, root, before_texts, delta_texts: (),
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001,ARG001
        calls.append(list(command))
        if len(calls) == 1:
            new_archive.mkdir()
            (new_archive / 'tasks.md').write_text(new_tasks, encoding='utf-8')
            return command_result(returncode=0, stdout='archived\n')
        guard_seen['source_exists'] = new_archive.exists()
        guard_seen['target_exists'] = canonical_new_archive.exists()
        guard_seen['old_exists'] = old_archive.exists()
        guard_seen['tasks'] = (canonical_new_archive / 'tasks.md').read_text(encoding='utf-8')
        return command_result(returncode=0, stdout='guard passed\n')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    code = module.main(['archive', 'demo-20260524-push-fix', '--yes'])

    assert code == 0
    assert calls == [
        ['openspec', 'archive', 'demo-20260524-push-fix', '--yes'],
        ['di-effect', 'repo', 'openspec', 'check', 'live-spec-diff'],
    ]
    assert guard_seen == {
        'source_exists': False,
        'target_exists': True,
        'old_exists': True,
        'tasks': '# Tasks: Demo\n\n## Status\n\n- State: archived\n- Progress: 1/1 completed\n\n## Implementation\n\n- [x] Done\n',
    }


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
