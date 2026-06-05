"""Tests for di_effect_tooling.mcp.runtime.host.venv."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.mcp.runtime.host.venv as venv_module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_text
from tests._namespace import command_result

# ============================================================================
# Private Helpers
# ============================================================================


def _write_pyproject(tmp_path: Path, name: object, *, dependencies: object) -> None:
    package_dir = tmp_path / 'packages' / name
    package_dir.mkdir(parents=True)
    dependency_lines = ''.join(f'  "{dependency}",\n' for dependency in dependencies)
    write_toml_text(
        package_dir.joinpath('pyproject.toml'),
        (f'[project]\nname = "{name}"\nversion = "0.1.0"\ndependencies = [\n{dependency_lines}]\n'),
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_parse_install_spec_extracts_name_and_specifier() -> None:
    parsed = venv_module._parse_install_spec('anyio>=4.5')
    assert parsed == ('anyio', '>=4.5')


def test_version_satisfies_for_simple_bounds() -> None:
    assert venv_module._version_satisfies('4.5.0', '>=4.5') is True
    assert venv_module._version_satisfies('4.4.9', '>=4.5') is False


def test_version_satisfies_for_compound_bounds() -> None:
    assert venv_module._version_satisfies('4.5.0', '>=4.5,<5.0') is True
    assert venv_module._version_satisfies('5.0.0', '>=4.5,<5.0') is False


def test_version_satisfies_returns_false_for_unsupported_versions() -> None:
    assert venv_module._version_satisfies('4.5.0rc1', '>=4.5') is False
    assert venv_module._version_satisfies('4.5.0', 'lolwat') is False


def test_parse_pip_show_version_extracts_value() -> None:
    value = venv_module._parse_pip_show_version('Name: pip\nVersion: 21.3.1\n')

    assert value == '21.3.1'


def test_parse_pip_show_version_returns_none_when_missing() -> None:
    value = venv_module._parse_pip_show_version('Name: pip\nSummary: installer\n')

    assert value is None


def test_installed_distribution_version_uses_pip_show(monkeypatch: pytest.MonkeyPatch) -> None:
    commands = []

    def fake_run_command(
        command: object, capture_output: object = False, **_kwargs: object
    ) -> object:
        commands.append((command, capture_output))
        return command_result(stdout='Name: pip\nVersion: 21.3.1\n')

    monkeypatch.setattr(venv_module, 'run_command', fake_run_command)

    value = venv_module._installed_distribution_version('python', 'pip')

    assert value == '21.3.1'
    assert commands == [(['python', '-m', 'pip', 'show', 'pip'], True)]


def test_installed_distribution_version_returns_none_when_pip_show_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run_command(
        _command: object, capture_output: object = False, **_kwargs: object
    ) -> object:
        assert capture_output is True
        return command_result(returncode=1)

    monkeypatch.setattr(venv_module, 'run_command', fake_run_command)

    value = venv_module._installed_distribution_version('python', 'missing')

    assert value is None


def test_ensure_module_import_skips_install_when_spec_satisfied(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    monkeypatch.setattr(venv_module, '_check_import', lambda *_args: True)
    monkeypatch.setattr(venv_module, '_check_install_spec', lambda *_args: True)
    monkeypatch.setattr(venv_module, '_install_spec', lambda *_args: calls.append('install'))
    venv_module._ensure_module_import('python', 'anyio', 'anyio>=4.5')
    assert calls == []


def test_ensure_mcp_installs_when_version_is_not_satisfied(monkeypatch: pytest.MonkeyPatch) -> None:
    installed = []
    monkeypatch.setattr(venv_module, '_check_import', lambda *_args: True)
    monkeypatch.setattr(venv_module, '_check_install_spec', lambda *_args: False)
    monkeypatch.setattr(venv_module, '_install_spec', lambda _python, spec: installed.append(spec))
    venv_module._ensure_mcp('python', 'mcp>=1.0.0')
    assert installed == ['mcp>=1.0.0']


def test_resolve_explicit_python_accepts_path_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(venv_module, 'find_executable', lambda name: '/opt/py/bin/' + name)

    resolved = venv_module._resolve_explicit_python('python3.12')  # noqa: SLF001

    assert resolved == '/opt/py/bin/python3.12'


def test_resolve_mcp_python_rejects_pre_python312_creation_interpreter(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        venv_module,
        '_resolve_layout',
        lambda *_args: SimpleNamespace(var_dirname='var', venv_dirname='venvs'),
    )
    monkeypatch.setattr(venv_module, '_resolve_runtime_spec', lambda *_args: SimpleNamespace())
    monkeypatch.setattr(
        venv_module, 'resolve_venv_path', lambda *_args, **_kwargs: tmp_path / 'mcp'
    )
    monkeypatch.setattr(venv_module, '_python_version', lambda _python_cmd: (3, 11))

    with pytest.raises(SystemExit, match='Python >= 3.12 required for MCP venv'):
        venv_module.resolve_mcp_python(
            repo_root_path=str(tmp_path),
            mcp_python=None,
            python_cmd='python3.11',
            ensure_venv_flag=True,
        )


def test_resolve_mcp_python_rejects_existing_pre_python312_managed_venv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    venv_python = tmp_path / 'mcp' / 'bin' / 'python'
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text('', encoding='utf-8')
    queried: list[str] = []
    monkeypatch.setattr(
        venv_module,
        '_resolve_layout',
        lambda *_args: SimpleNamespace(var_dirname='var', venv_dirname='venvs'),
    )
    monkeypatch.setattr(venv_module, '_resolve_runtime_spec', lambda *_args: SimpleNamespace())
    monkeypatch.setattr(
        venv_module, 'resolve_venv_path', lambda *_args, **_kwargs: tmp_path / 'mcp'
    )

    def fake_python_version(python_cmd: str) -> tuple[int, int]:
        queried.append(python_cmd)
        return 3, 11

    monkeypatch.setattr(venv_module, '_python_version', fake_python_version)

    with pytest.raises(SystemExit, match='Python >= 3.12 required for MCP venv'):
        venv_module.resolve_mcp_python(
            repo_root_path=str(tmp_path),
            mcp_python=None,
            python_cmd='python3.12',
            ensure_venv_flag=False,
        )

    assert queried == [str(venv_python)]


def test_resolve_explicit_python_preserves_repo_venv_symlink_path(tmp_path: Path) -> None:
    target = tmp_path / 'python3.12'
    target.write_text('', encoding='utf-8')
    candidate = tmp_path / 'var' / 'venvs' / 'mcp' / 'bin' / 'python'
    candidate.parent.mkdir(parents=True)
    try:
        candidate.symlink_to(target)
    except OSError as exc:
        pytest.skip(str(exc))

    resolved = venv_module._resolve_explicit_python(str(candidate))  # noqa: SLF001

    assert resolved == str(candidate.absolute())


def test_resolve_mcp_python_uses_resolved_explicit_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(venv_module, 'find_executable', lambda name: '/opt/py/bin/' + name)

    resolved = venv_module.resolve_mcp_python(
        repo_root_path='.',
        mcp_python='python3.12',
        python_cmd='python',
        ensure_venv_flag=False,
    )

    assert resolved == '/opt/py/bin/python3.12'


def test_resolve_repo_packages_includes_internal_dependency_closure(tmp_path: Path) -> None:
    _write_pyproject(
        tmp_path,
        'di-effect-core',
        dependencies=[],
    )
    _write_pyproject(
        tmp_path,
        'di-effect-governance',
        dependencies=['di-effect-core>=0.3.1'],
    )
    _write_pyproject(
        tmp_path,
        'di-effect-tooling',
        dependencies=['di-effect-governance>=0.3.1'],
    )

    resolved = venv_module._resolve_repo_packages(str(tmp_path), ['di-effect-tooling'])  # noqa: SLF001

    assert [path.name for path in resolved] == [
        'di-effect-core',
        'di-effect-governance',
        'di-effect-tooling',
    ]
