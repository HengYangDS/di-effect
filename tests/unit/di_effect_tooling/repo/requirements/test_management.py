"""Tests for di_effect_tooling.repo.requirements.runtime.installation."""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

import di_effect_tooling.repo.requirements.runtime.installation as module
from tests._factories import repository_root
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_resolve_requirements_path_prefers_lock(tmp_path: Path) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    lock_path = requirements_dir / 'requirements-dev.lock'
    txt_path = requirements_dir / 'requirements-dev.txt'
    lock_path.write_text('lock\n', encoding='utf-8')
    txt_path.write_text('txt\n', encoding='utf-8')

    resolved = module.resolve_requirements_path(
        root=tmp_path,
        group='dev',
    )

    assert resolved == lock_path


def test_resolve_requirements_path_falls_back_to_txt(tmp_path: Path) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    txt_path = requirements_dir / 'requirements-dev.txt'
    txt_path.write_text('txt\n', encoding='utf-8')

    resolved = module.resolve_requirements_path(
        root=tmp_path,
        group='dev',
    )

    assert resolved == txt_path


def test_resolve_requirements_path_requires_lock(tmp_path: Path) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.txt').write_text('txt\n', encoding='utf-8')

    with pytest.raises(FileNotFoundError, match='requirements-dev.lock'):
        module.resolve_requirements_path(
            root=tmp_path,
            group='dev',
            require_lock=True,
        )


def test_build_install_command_for_pip(tmp_path: Path) -> None:
    command = module._build_install_command(  # noqa: SLF001
        installer='pip',
        requirements_path=tmp_path / 'requirements.lock',
        python_cmd='python3.12',
    )

    assert command == [
        'python3.12',
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '-r',
        str(tmp_path / 'requirements.lock'),
    ]


def test_repo_root_from_script_resolves_checkout_root() -> None:
    root = module._repo_root_from_script()  # noqa: SLF001

    assert (root / 'pyproject.toml').is_file()
    assert (root / 'packages').is_dir()


def test_root_launcher_filters_false_marker_requirements_during_import_repair(
    tmp_path: Path,
) -> None:
    root = repository_root()
    requirements_path = tmp_path / '.config' / 'requirements' / 'requirements-dev.lock'
    requirements_path.parent.mkdir(parents=True)
    requirements_path.write_text(
        '\n'.join(
            [
                'keep-package==1.0',
                "skip-package==1.0 ; platform_machine == 'not-a-real-machine'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    installed_payload_path = tmp_path / 'installed-requirements.txt'
    fake_python = tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python3.12'
    fake_python.parent.mkdir(parents=True)
    fake_python.write_text(
        '\n'.join(
            [
                '#!/bin/sh',
                'set -eu',
                'if [ "${1:-}" = "-c" ]; then',
                '\texit 1',
                'fi',
                'if [ "${1:-}" = "-m" ] && [ "${2:-}" = "pip" ]; then',
                '\trequirement_path=""',
                '\tprevious=""',
                '\tfor arg in "$@"; do',
                '\t\tif [ "$previous" = "-r" ]; then',
                '\t\t\trequirement_path="$arg"',
                '\t\tfi',
                '\t\tprevious="$arg"',
                '\tdone',
                f'\tcp "$requirement_path" {shlex.quote(str(installed_payload_path))}',
                '\texit 0',
                'fi',
                f'exec {shlex.quote(sys.executable)} "$@"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    fake_python.chmod(0o755)

    result = subprocess.run(
        [str(root / 'di-effect'), 'env', 'doctor'],
        check=False,
        env={
            'DI_EFFECT_REPO_ROOT': str(tmp_path),
            'PATH': os.environ.get('PATH', ''),
        },
        stderr=subprocess.PIPE,
        stdout=subprocess.PIPE,
        universal_newlines=True,
    )

    assert result.returncode == 1
    assert installed_payload_path.read_text(encoding='utf-8') == 'keep-package==1.0\n'


def test_python_version_raises_when_command_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: command_result(returncode=2, stderr='boom'),
    )

    with pytest.raises(RuntimeError, match='Failed to query python version: python3.12'):
        module._python_version('python3.12')  # noqa: SLF001


def test_run_commands_returns_first_non_zero_exit_code(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def _fake_run_command(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        calls.append(list(command))
        return command_result(returncode=0 if len(calls) == 1 else 7)

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    exit_code = module._run_commands(  # noqa: SLF001
        (
            ('python', '-m', 'pip', 'install', '-r', 'a.txt'),
            ('python', '-m', 'pip', 'install', '-r', 'b.txt'),
        ),
        dry_run=False,
    )

    assert exit_code == 7
    assert calls == [
        ['python', '-m', 'pip', 'install', '-r', 'a.txt'],
        ['python', '-m', 'pip', 'install', '-r', 'b.txt'],
    ]


def test_run_commands_filters_false_marker_requirements(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    requirements_path = tmp_path / 'requirements-dev.lock'
    requirements_path.write_text(
        '\n'.join(
            [
                'keep-package==1.0',
                "skip-package==1.0 ; platform_machine == 'not-a-real-machine'",
            ]
        ),
        encoding='utf-8',
    )
    calls = []
    installed_payloads = []

    def _fake_run_command(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        argv = list(command)
        calls.append(argv)
        installed_payloads.append(Path(str(argv[-1])).read_text(encoding='utf-8'))
        return command_result()

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    exit_code = module._run_commands(  # noqa: SLF001
        (('python', '-m', 'pip', 'install', '-r', str(requirements_path)),),
        dry_run=False,
    )

    assert exit_code == 0
    assert calls[0][-1] != str(requirements_path)
    assert installed_payloads == ['keep-package==1.0\n']
    assert not Path(str(calls[0][-1])).exists()
