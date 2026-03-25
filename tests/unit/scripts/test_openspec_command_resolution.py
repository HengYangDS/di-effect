"""Portability tests for OpenSpec command resolution helpers."""

from scripts.maintenance import archive_openspec_change as archive_module
from scripts.run import run_openspec_full_chain_drill as drill_module


def test_archive_resolve_openspec_command_prefers_pwsh_for_ps1(monkeypatch):
    def _fake_which(name):  # noqa: ANN001
        mapping = {
            'openspec.ps1': '/tmp/openspec.ps1',
            'pwsh': '/usr/bin/pwsh',
        }
        return mapping.get(name)

    monkeypatch.setattr(archive_module.shutil, 'which', _fake_which)
    assert archive_module._resolve_openspec_command() == [  # noqa: SLF001
        '/usr/bin/pwsh',
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-File',
        '/tmp/openspec.ps1',
    ]


def test_drill_resolve_openspec_command_falls_back_to_windows_powershell(monkeypatch):
    def _fake_which(name):  # noqa: ANN001
        mapping = {
            'openspec.ps1': 'C:/tools/openspec.ps1',
            'powershell.exe': 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',
        }
        return mapping.get(name)

    monkeypatch.setattr(drill_module.shutil, 'which', _fake_which)
    assert drill_module._resolve_openspec_command() == [  # noqa: SLF001
        'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-File',
        'C:/tools/openspec.ps1',
    ]
