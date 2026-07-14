"""Tests for process command resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.process.commands.discovery as resolve_commands

# ============================================================================
# Tests
# ============================================================================


def test_find_executable_prefers_current_interpreter_sibling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        resolve_commands,
        '_find_interpreter_sibling_executable',
        lambda _name: 'runtime-bin/lint-imports',
    )
    monkeypatch.setattr(
        resolve_commands.shutil,
        'which',
        lambda _name: 'ambient-bin/lint-imports',
    )

    assert resolve_commands.find_executable('lint-imports') == ('runtime-bin/lint-imports')


def test_find_executable_falls_back_to_path_when_runtime_has_no_sibling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        resolve_commands,
        '_find_interpreter_sibling_executable',
        lambda _name: None,
    )
    monkeypatch.setattr(
        resolve_commands.shutil,
        'which',
        lambda _name: 'ambient-bin/vale',
    )

    assert resolve_commands.find_executable('vale') == 'ambient-bin/vale'


def test_resolve_windows_powershell_host_prefers_pwsh(monkeypatch: pytest.MonkeyPatch) -> None:
    executables = {'pwsh': '/usr/bin/pwsh'}
    monkeypatch.setattr(
        resolve_commands,
        'find_executable',
        executables.get,
    )

    assert resolve_commands.resolve_windows_powershell_host() == '/usr/bin/pwsh'


def test_resolve_windows_powershell_host_returns_none_when_optional(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(resolve_commands, 'find_executable', lambda _name: None)

    assert resolve_commands.resolve_windows_powershell_host(required=False) is None


def test_resolve_windows_powershell_host_raises_when_required(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(resolve_commands, 'find_executable', lambda _name: None)

    with pytest.raises(RuntimeError, match='No PowerShell host found on PATH'):
        resolve_commands.resolve_windows_powershell_host()


def test_resolve_local_openspec_command_prefers_cmd_wrapper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executables = {'openspec.cmd': 'C:/tools/openspec.cmd'}
    monkeypatch.setattr(
        resolve_commands,
        'find_executable',
        executables.get,
    )

    assert resolve_commands.resolve_local_openspec_command() == ['C:/tools/openspec.cmd']


def test_resolve_local_openspec_command_wraps_powershell_script(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executables = {'openspec.ps1': '/tmp/openspec.ps1'}
    monkeypatch.setattr(
        resolve_commands,
        'find_executable',
        executables.get,
    )
    monkeypatch.setattr(
        resolve_commands,
        'resolve_windows_powershell_host',
        lambda required=False: '/usr/bin/pwsh',
    )

    assert resolve_commands.resolve_local_openspec_command() == [
        '/usr/bin/pwsh',
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-File',
        '/tmp/openspec.ps1',
    ]


def test_resolve_local_openspec_command_raises_for_unrunnable_ps1_when_strict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executables = {'openspec.ps1': '/tmp/openspec.ps1'}
    monkeypatch.setattr(
        resolve_commands,
        'find_executable',
        executables.get,
    )
    monkeypatch.setattr(
        resolve_commands,
        'resolve_windows_powershell_host',
        lambda required=False: None,
    )

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        resolve_commands.resolve_local_openspec_command(strict_powershell_host=True)


def test_resolve_openspec_command_prefers_local_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed = {'strict_powershell_host': None}

    def _fake_resolve_local_openspec_command(
        *,
        strict_powershell_host: bool,
    ) -> list[str]:
        observed['strict_powershell_host'] = strict_powershell_host
        return ['C:/tools/openspec.cmd']

    monkeypatch.setattr(
        resolve_commands,
        'resolve_local_openspec_command',
        _fake_resolve_local_openspec_command,
    )

    assert resolve_commands.resolve_openspec_command(strict_powershell_host=True) == [
        'C:/tools/openspec.cmd'
    ]
    assert observed['strict_powershell_host'] is True


def test_resolve_openspec_command_falls_back_to_npx_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        resolve_commands,
        'resolve_local_openspec_command',
        lambda *, strict_powershell_host: None,
    )
    monkeypatch.setattr(
        resolve_commands,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: [
            'C:/tools/npx.cmd',
            '--yes',
            package,
        ],
    )

    assert resolve_commands.resolve_openspec_command(strict_powershell_host=True) == [
        'C:/tools/npx.cmd',
        '--yes',
        '@fission-ai/openspec',
    ]


def test_resolve_openspec_command_raises_when_local_and_npx_are_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        resolve_commands,
        'resolve_local_openspec_command',
        lambda *, strict_powershell_host: None,
    )
    monkeypatch.setattr(
        resolve_commands,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: None,
    )

    with pytest.raises(RuntimeError, match='OpenSpec CLI is not available'):
        resolve_commands.resolve_openspec_command(strict_powershell_host=True)


def test_resolve_openspec_command_propagates_local_resolution_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise_runtime_error(*, strict_powershell_host: bool) -> list[str]:
        raise RuntimeError('Found openspec.ps1 but no PowerShell host is available on PATH.')

    monkeypatch.setattr(
        resolve_commands,
        'resolve_local_openspec_command',
        _raise_runtime_error,
    )

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        resolve_commands.resolve_openspec_command(strict_powershell_host=True)


def test_resolve_npx_command_prefers_named_executable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        resolve_commands.shutil,
        'which',
        lambda name: '/usr/local/bin/markdownlint-cli2' if name == 'markdownlint-cli2' else None,
    )

    assert resolve_commands.resolve_npx_command(
        'markdownlint-cli2@0.22.1',
        exec_name='markdownlint-cli2',
        install_hint='install markdownlint',
    ) == ['/usr/local/bin/markdownlint-cli2']


def test_resolve_npx_command_falls_back_to_npx_package(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        resolve_commands.shutil,
        'which',
        lambda name: '/usr/bin/npx' if name == 'npx' else None,
    )

    assert resolve_commands.resolve_npx_command(
        'markdownlint-cli2@0.22.1',
        exec_name='markdownlint-cli2',
        install_hint='install markdownlint',
    ) == ['/usr/bin/npx', '--yes', 'markdownlint-cli2@0.22.1']


def test_build_npx_command_returns_nominal_fallback_when_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(resolve_commands.shutil, 'which', lambda _name: None)

    assert resolve_commands.build_npx_command(
        'markdownlint-cli2@0.22.1',
        exec_name='markdownlint-cli2',
    ) == ['npx', '--yes', 'markdownlint-cli2@0.22.1']


def test_resolve_npx_command_returns_none_when_optional_and_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(resolve_commands.shutil, 'which', lambda _name: None)

    assert (
        resolve_commands.resolve_npx_command(
            'markdownlint-cli2@0.22.1',
            exec_name='markdownlint-cli2',
            install_hint='install markdownlint',
            required=False,
        )
        is None
    )


def test_resolve_npx_command_exits_when_required_and_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed = {}
    monkeypatch.setattr(resolve_commands.shutil, 'which', lambda _name: None)
    monkeypatch.setattr(
        resolve_commands,
        '_emit_process_issue_report',
        lambda title, **kwargs: observed.update({'title': title, 'kwargs': kwargs}),
    )

    with pytest.raises(SystemExit) as exc_info:
        resolve_commands.resolve_npx_command(
            'markdownlint-cli2@0.22.1',
            exec_name='markdownlint-cli2',
            install_hint='install markdownlint',
        )

    assert exc_info.value.code == 1
    assert observed['title'] == 'NPX Package Not Available'
