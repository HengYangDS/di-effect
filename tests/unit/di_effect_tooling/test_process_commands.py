"""Tests for di_effect_tooling.process.commands."""

# ============================================================================
# Imports
# ============================================================================

import sys

import pytest

import di_effect_tooling.process.commands as module
from di_effect_tooling.process.commands import run_timed_command

# ============================================================================
# Tests
# ============================================================================


def test_run_timed_command_captures_stdout_and_stderr():
    result = run_timed_command(
        [
            sys.executable,
            '-c',
            'import sys; sys.stdout.write("out"); sys.stderr.write("err")',
        ]
    )
    assert result.returncode == 0
    assert result.stdout == 'out'
    assert result.stderr == 'err'
    assert result.elapsed >= 0.0
    assert result.timed_out is False


def test_run_timed_command_timeout_sets_flag():
    result = run_timed_command(
        [
            sys.executable,
            '-c',
            'import time; time.sleep(0.5)',
        ],
        timeout=0.01,
    )
    assert result.returncode == 124
    assert result.timed_out is True
    assert result.elapsed >= 0.0


def test_decode_external_text_replaces_invalid_utf8_bytes():
    payload = b'prefix\xffsuffix'

    assert module.decode_external_text(payload) == 'prefix\ufffdsuffix'


def test_decode_external_text_returns_empty_string_for_none():
    assert module.decode_external_text(None) == ''


def test_resolve_windows_powershell_host_prefers_pwsh(monkeypatch):
    executables = {'pwsh': '/usr/bin/pwsh'}
    monkeypatch.setattr(
        module,
        'find_executable',
        executables.get,
    )

    assert module.resolve_windows_powershell_host() == '/usr/bin/pwsh'


def test_resolve_windows_powershell_host_returns_none_when_optional(monkeypatch):
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    assert module.resolve_windows_powershell_host(required=False) is None


def test_resolve_windows_powershell_host_raises_when_required(monkeypatch):
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    with pytest.raises(RuntimeError, match='No PowerShell host found on PATH'):
        module.resolve_windows_powershell_host()


def test_resolve_local_openspec_command_prefers_cmd_wrapper(monkeypatch):
    executables = {'openspec.cmd': 'C:/tools/openspec.cmd'}
    monkeypatch.setattr(
        module,
        'find_executable',
        executables.get,
    )

    assert module.resolve_local_openspec_command() == ['C:/tools/openspec.cmd']


def test_resolve_local_openspec_command_wraps_powershell_script(monkeypatch):
    executables = {'openspec.ps1': '/tmp/openspec.ps1'}
    monkeypatch.setattr(
        module,
        'find_executable',
        executables.get,
    )
    monkeypatch.setattr(
        module,
        'resolve_windows_powershell_host',
        lambda required=False: '/usr/bin/pwsh',
    )

    assert module.resolve_local_openspec_command() == [
        '/usr/bin/pwsh',
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-File',
        '/tmp/openspec.ps1',
    ]


def test_resolve_local_openspec_command_raises_for_unrunnable_ps1_when_strict(monkeypatch):
    executables = {'openspec.ps1': '/tmp/openspec.ps1'}
    monkeypatch.setattr(
        module,
        'find_executable',
        executables.get,
    )
    monkeypatch.setattr(module, 'resolve_windows_powershell_host', lambda required=False: None)

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        module.resolve_local_openspec_command(strict_powershell_host=True)


def test_resolve_openspec_command_prefers_local_resolution(monkeypatch):
    observed = {'strict_powershell_host': None}

    def _fake_resolve_local_openspec_command(*, strict_powershell_host):  # noqa: ANN001
        observed['strict_powershell_host'] = strict_powershell_host
        return ['C:/tools/openspec.cmd']

    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        _fake_resolve_local_openspec_command,
    )

    assert module.resolve_openspec_command(strict_powershell_host=True) == ['C:/tools/openspec.cmd']
    assert observed['strict_powershell_host'] is True


def test_resolve_openspec_command_falls_back_to_npx_package(monkeypatch):
    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        lambda *, strict_powershell_host: None,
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

    assert module.resolve_openspec_command(strict_powershell_host=True) == [
        'C:/tools/npx.cmd',
        '--yes',
        '@fission-ai/openspec',
    ]


def test_resolve_openspec_command_raises_when_local_and_npx_are_unavailable(monkeypatch):
    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        lambda *, strict_powershell_host: None,
    )
    monkeypatch.setattr(
        module,
        'resolve_npx_command',
        lambda package, *, install_hint, required=False: None,
    )

    with pytest.raises(RuntimeError, match='OpenSpec CLI is not available'):
        module.resolve_openspec_command(strict_powershell_host=True)


def test_resolve_openspec_command_propagates_local_resolution_error(monkeypatch):
    def _raise_runtime_error(*, strict_powershell_host):  # noqa: ANN001
        raise RuntimeError('Found openspec.ps1 but no PowerShell host is available on PATH.')

    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        _raise_runtime_error,
    )

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        module.resolve_openspec_command(strict_powershell_host=True)


def test_resolve_npx_command_returns_explicit_executable_when_available(monkeypatch):
    executables = {'gitlab-ci-local': 'C:/tools/gitlab-ci-local.cmd'}
    monkeypatch.setattr(
        module.shutil,
        'which',
        executables.get,
    )

    assert module.resolve_npx_command(
        'gitlab-ci-local',
        exec_name='gitlab-ci-local',
        install_hint='install it',
    ) == ['C:/tools/gitlab-ci-local.cmd']


def test_resolve_npx_command_returns_none_when_optional_and_unavailable(monkeypatch):
    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)

    assert (
        module.resolve_npx_command(
            '@fission-ai/openspec',
            install_hint='install it',
            required=False,
        )
        is None
    )


def test_resolve_config_path_emits_report_when_missing(monkeypatch, tmp_path):
    emitted = []
    missing = tmp_path / 'missing.toml'
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    assert module.resolve_config_path(missing, root=tmp_path, label='Config') is None

    report = emitted[-1]
    assert report.startswith('Config Not Found\n')
    assert 'Summary' in report
    assert 'Path' in report
    assert 'missing.toml' in report


def test_require_executable_emits_report_when_missing(monkeypatch):
    emitted = []
    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    assert module.require_executable('npm', install_hint='Install Node first.') is None

    report = emitted[-1]
    assert report.startswith('Executable Not Available\n')
    assert 'Summary' in report
    assert 'Name' in report
    assert 'npm' in report
    assert 'Hint' in report
    assert 'Install Node first.' in report


def test_find_executable_falls_back_to_interpreter_sibling(monkeypatch, tmp_path):
    scripts_dir = tmp_path / 'Scripts'
    scripts_dir.mkdir()
    python_executable = scripts_dir / 'python.exe'
    python_executable.write_text('', encoding='utf-8')
    ty_name = 'ty.exe' if module.os.name == 'nt' else 'ty'
    ty_executable = scripts_dir / ty_name
    ty_executable.write_text('', encoding='utf-8')

    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)
    monkeypatch.setattr(module.sys, 'executable', str(python_executable))

    assert module.find_executable('ty') == str(ty_executable)


def test_find_executable_prefers_unresolved_interpreter_sibling_for_venv_symlink(
    monkeypatch,
    tmp_path,
):
    real_bin = tmp_path / 'real-bin'
    real_bin.mkdir()
    real_python = real_bin / 'python'
    real_python.write_text('', encoding='utf-8')

    venv_bin = tmp_path / '.venv' / 'bin'
    venv_bin.mkdir(parents=True)
    venv_python = venv_bin / 'python'
    venv_python.symlink_to(real_python)
    deptry_executable = venv_bin / 'deptry'
    deptry_executable.write_text('', encoding='utf-8')

    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)
    monkeypatch.setattr(module.sys, 'executable', str(venv_python))

    assert module.find_executable('deptry') == str(deptry_executable)


def test_resolve_npx_command_emits_report_when_required_and_missing(monkeypatch):
    emitted = []
    monkeypatch.setattr(module.shutil, 'which', lambda _name: None)
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    with pytest.raises(SystemExit):
        module.resolve_npx_command(
            '@fission-ai/openspec',
            exec_name='openspec',
            install_hint='Install Node and npx.',
            required=True,
        )

    report = emitted[-1]
    assert report.startswith('NPX Package Not Available\n')
    assert 'Package' in report
    assert '@fission-ai/openspec' in report
    assert 'Executable' in report
    assert 'openspec' in report
    assert 'Install Node and npx.' in report
