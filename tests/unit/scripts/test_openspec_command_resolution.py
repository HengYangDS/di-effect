"""Portability tests for OpenSpec command resolution helpers."""

import pytest

from scripts.maintenance import archive_openspec_change as archive_module
from scripts.run import run_openspec_full_chain_drill as drill_module


def test_archive_resolve_openspec_command_uses_shared_resolution(monkeypatch):
    observed = {'strict_powershell_host': None}

    def _fake_resolve_openspec_command(*, strict_powershell_host):  # noqa: ANN001
        observed['strict_powershell_host'] = strict_powershell_host
        return ['/tmp/openspec']

    monkeypatch.setattr(
        archive_module,
        'resolve_openspec_command',
        _fake_resolve_openspec_command,
    )

    assert archive_module._resolve_openspec_command() == ['/tmp/openspec']  # noqa: SLF001
    assert observed['strict_powershell_host'] is True


def test_drill_resolve_openspec_command_uses_shared_resolution(monkeypatch):
    observed = {'strict_powershell_host': None}

    def _fake_resolve_openspec_command(*, strict_powershell_host):  # noqa: ANN001
        observed['strict_powershell_host'] = strict_powershell_host
        return ['C:/tools/openspec.cmd']

    monkeypatch.setattr(
        drill_module,
        'resolve_openspec_command',
        _fake_resolve_openspec_command,
    )

    assert drill_module._resolve_openspec_command() == ['C:/tools/openspec.cmd']  # noqa: SLF001
    assert observed['strict_powershell_host'] is True


def test_drill_resolve_openspec_command_propagates_shared_resolution_error(monkeypatch):
    def _raise_runtime_error(*, strict_powershell_host):  # noqa: ANN001
        raise RuntimeError('Found openspec.ps1 but no PowerShell host is available on PATH.')

    monkeypatch.setattr(
        drill_module,
        'resolve_openspec_command',
        _raise_runtime_error,
    )

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        drill_module._resolve_openspec_command()  # noqa: SLF001
