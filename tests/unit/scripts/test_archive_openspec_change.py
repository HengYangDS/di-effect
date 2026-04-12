"""Tests for scripts.maintenance.archive_openspec_change."""

from types import SimpleNamespace

import pytest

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
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/1 completed',
                '- Last Updated: 2026-03-25',
                '',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: (
            calls.append((list(command), kwargs))
            or SimpleNamespace(
                returncode=0,
                stdout="Change 'demo' archived as '2026-03-25-demo'.\n",
                stderr='',
            )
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
    assert any("archived as '2026-03-25-demo'" in line for line in lines)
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


def test_run_rejects_zero_exit_archive_when_active_change_still_exists(monkeypatch, tmp_path):
    cleanup_called = {'value': False}
    active_change_dir = tmp_path / 'openspec' / 'changes' / 'demo'
    active_change_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: SimpleNamespace(
            returncode=0,
            stdout='Aborted. No files were changed.\n',
            stderr='',
        ),
    )
    monkeypatch.setattr(
        module,
        'apply_archive_cleanup',
        lambda archive_root: cleanup_called.update(value=True) or [],
    )
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='demo', yes=True, skip_specs=False))  # noqa: SLF001

    assert exit_code == 1
    assert cleanup_called['value'] is False
    assert active_change_dir.is_dir()
    assert any(line == 'Aborted. No files were changed.' for line in lines)
    assert any(
        'OpenSpec archive reported success but made no state change.' in line for line in lines
    )
    assert any('OpenSpec archive failed before repo-local cleanup.' in line for line in lines)


def test_run_suggests_skip_specs_for_spec_patch_drift_on_zero_exit(monkeypatch, tmp_path):
    cleanup_called = {'value': False}
    active_change_dir = tmp_path / 'openspec' / 'changes' / 'demo'
    active_change_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: SimpleNamespace(
            returncode=0,
            stdout=(
                'Specs to update:\n'
                '  openspec-validation: update\n'
                'openspec-validation MODIFIED failed for header '
                '"### Requirement: Example" - not found\n'
                'Aborted. No files were changed.\n'
            ),
            stderr='',
        ),
    )
    monkeypatch.setattr(
        module,
        'apply_archive_cleanup',
        lambda archive_root: cleanup_called.update(value=True) or [],
    )
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='demo', yes=True, skip_specs=False))  # noqa: SLF001

    assert exit_code == 1
    assert cleanup_called['value'] is False
    assert active_change_dir.is_dir()
    assert any(
        'OpenSpec archive likely aborted while patching live specs; delta requirement headers do not match the current live spec.'
        in line
        for line in lines
    )
    assert any(
        'If live specs are already synchronized elsewhere, rerun archive with --skip-specs: python -m scripts.maintenance.archive_openspec_change demo --yes --skip-specs'
        in line
        for line in lines
    )
    assert any('OpenSpec archive failed before repo-local cleanup.' in line for line in lines)


def test_run_reports_canonical_layout_when_cleanup_is_noop(monkeypatch, tmp_path):
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 2/2 completed',
                '- Last Updated: 2026-03-25',
                '',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="Change 'demo' archived as '2026-03-25-demo'.\n",
            stderr='',
        ),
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
    archive_dir = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo'
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 3/3 completed',
                '- Last Updated: 2026-03-25',
                '',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: (
            calls.append((list(command), kwargs))
            or SimpleNamespace(
                returncode=0,
                stdout="Change 'demo' archived as '2026-03-25-demo'.\n",
                stderr='',
            )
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


def test_run_fails_when_archive_postconditions_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda command, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="Change 'demo' archived as '2026-03-25-demo'.\n",
            stderr='',
        ),
    )
    monkeypatch.setattr(module, 'apply_archive_cleanup', lambda archive_root: [])
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(change='demo', yes=False, skip_specs=False))  # noqa: SLF001

    assert exit_code == 1
    assert any(
        'Archive postcondition failed: canonical archive directory was not found.' in line
        for line in lines
    )


def test_resolve_openspec_command_uses_shared_local_resolution(monkeypatch):
    observed = {'strict_powershell_host': None}

    def _fake_resolve_openspec_command(*, strict_powershell_host):
        observed['strict_powershell_host'] = strict_powershell_host
        return [r'C:\tools\openspec.cmd']

    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        _fake_resolve_openspec_command,
    )

    assert module._resolve_openspec_command() == [r'C:\tools\openspec.cmd']  # noqa: SLF001
    assert observed['strict_powershell_host'] is True


def test_resolve_openspec_command_returns_shared_fallback(monkeypatch):
    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        lambda *, strict_powershell_host: ['npx', '--yes', '@fission-ai/openspec'],
    )

    assert module._resolve_openspec_command() == ['npx', '--yes', '@fission-ai/openspec']  # noqa: SLF001


def test_resolve_openspec_command_propagates_shared_resolution_error(monkeypatch):
    def _raise_runtime_error(*, strict_powershell_host):
        raise RuntimeError('Found openspec.ps1 but no PowerShell host is available on PATH.')

    monkeypatch.setattr(
        module,
        'resolve_openspec_command',
        _raise_runtime_error,
    )

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        module._resolve_openspec_command()  # noqa: SLF001
