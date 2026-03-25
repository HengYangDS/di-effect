"""Tests for scripts.maintenance.archive_openspec_change."""

from types import SimpleNamespace

from scripts.maintenance import archive_openspec_change as module

# ============================================================================
# Helpers
# ============================================================================


def _capture_lines(monkeypatch):
    lines = []
    monkeypatch.setattr(module, 'emit_line', lines.append)
    return lines


# ============================================================================
# Tests
# ============================================================================


def test_run_calls_official_archive_then_cleanup(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: (
            calls.append((list(command), kwargs))
            or SimpleNamespace(returncode=0, stdout='archived\n', stderr='')
        ),
    )
    monkeypatch.setattr(
        module,
        'apply_archive_cleanup',
        lambda archive_root: ['SYNC_STATUS {0}'.format(archive_root / '2026-03-25-demo/tasks.md')],
    )
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='demo', yes=True, skip_specs=False))  # noqa: SLF001

    assert exit_code == 0
    assert calls == [
        (
            ['openspec', 'archive', 'demo', '--yes'],
            {'cwd': tmp_path, 'capture_output': True, 'check': False},
        )
    ]
    assert any('Running official archive command' in line for line in lines)
    assert any(line == 'archived' for line in lines)
    assert any('Applied repo-local archive cleanup actions:' in line for line in lines)
    assert any('SYNC_STATUS' in line for line in lines)
    assert any('Archive closeout completed for demo.' in line for line in lines)


def test_run_returns_archive_failure_without_cleanup(monkeypatch, tmp_path):
    cleanup_called = {'value': False}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: SimpleNamespace(returncode=2, stdout='', stderr='bad archive\n'),
    )
    monkeypatch.setattr(
        module,
        'apply_archive_cleanup',
        lambda archive_root: cleanup_called.update(value=True) or [],
    )
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='demo', yes=False, skip_specs=False))  # noqa: SLF001

    assert exit_code == 2
    assert cleanup_called['value'] is False
    assert any(line == 'bad archive' for line in lines)
    assert any('OpenSpec archive failed before repo-local cleanup.' in line for line in lines)


def test_run_reports_canonical_layout_when_cleanup_is_noop(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: SimpleNamespace(returncode=0, stdout='', stderr=''),
    )
    monkeypatch.setattr(module, 'apply_archive_cleanup', lambda archive_root: [])
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='demo', yes=False, skip_specs=False))  # noqa: SLF001

    assert exit_code == 0
    assert any('Archive layout already canonical after official archive.' in line for line in lines)


def test_run_rejects_blank_change(monkeypatch):
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='   ', yes=False, skip_specs=False))  # noqa: SLF001

    assert exit_code == 1
    assert lines == ['Change name is required.']


def test_run_passes_skip_specs_to_official_archive(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: (
            calls.append((list(command), kwargs))
            or SimpleNamespace(returncode=0, stdout='', stderr='')
        ),
    )
    monkeypatch.setattr(module, 'apply_archive_cleanup', lambda archive_root: [])

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(change='demo', yes=True, skip_specs=True)
    )

    assert exit_code == 0
    assert calls == [
        (
            ['openspec', 'archive', 'demo', '--yes', '--skip-specs'],
            {'cwd': tmp_path, 'capture_output': True, 'check': False},
        )
    ]


def test_resolve_openspec_command_prefers_windows_cmd_wrapper(monkeypatch):
    def _fake_which(name):
        return {'openspec.cmd': r'C:\tools\openspec.cmd'}.get(name)

    monkeypatch.setattr(
        module.shutil,
        'which',
        _fake_which,
    )

    assert module._resolve_openspec_command() == [r'C:\tools\openspec.cmd']  # noqa: SLF001


def test_resolve_openspec_command_falls_back_to_powershell_script(monkeypatch):
    def _fake_which(name):
        return {
            'openspec.ps1': r'C:\tools\openspec.ps1',
            'powershell.exe': r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe',
        }.get(name)

    monkeypatch.setattr(
        module.shutil,
        'which',
        _fake_which,
    )

    assert module._resolve_openspec_command() == [  # noqa: SLF001
        r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe',
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-File',
        r'C:\tools\openspec.ps1',
    ]
