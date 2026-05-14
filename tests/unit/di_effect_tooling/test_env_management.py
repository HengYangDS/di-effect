"""Tests for di_effect_tooling.repo.host_env.runtime.reconciliation."""

# ============================================================================
# Imports
# ============================================================================

import os
from contextlib import contextmanager
from pathlib import Path

import pytest

import di_effect_tooling.repo.host_env.runtime.locking as env_lock
import di_effect_tooling.repo.host_env.runtime.reconciliation as env_management
from di_effect_tooling.repo.host_env.contract import HostEnvContract
from di_effect_tooling.repo.host_env.runtime.status import HostEnvStatus
from di_effect_tooling.repo.host_env.runtime.status import emit_host_env_status

# ============================================================================
# Private Helpers
# ============================================================================


@contextmanager
def _noop_lock(_contract: object) -> None:
    yield


def _contract(tmp_path: Path) -> HostEnvContract:
    return HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=tmp_path / 'pixi.toml',
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(tmp_path / '.venv',),
    )


def _write_manifest_and_lock(contract: HostEnvContract) -> None:
    contract.manifest_path.write_text(
        """
[workspace]
name = "di-effect"
channels = ["conda-forge"]
platforms = ["osx-arm64"]

[dependencies]
python = "3.12.*"
pip = "*"

[environments]
di-effect = []
""".strip()
        + '\n',
        encoding='utf-8',
    )
    contract.lock_path.write_text('version: 6\n', encoding='utf-8')


def _write_root_command(contract: HostEnvContract) -> None:
    command_path = contract.root / 'di-effect'
    command_path.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
    if os.name != 'nt':
        command_path.chmod(0o755)


def _write_current_command_shim(contract: HostEnvContract) -> Path:
    command_path = env_management._host_env_command_shim_path(contract)  # noqa: SLF001
    env_management._write_host_env_command_shim(  # noqa: SLF001
        contract,
        command_path=command_path,
    )
    return command_path


# ============================================================================
# Tests
# ============================================================================


def test_resolve_host_env_manager_prefers_explicit_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    contract = _contract(tmp_path)

    def _which(name: str) -> str:
        return '/usr/local/bin/{}'.format(name.rsplit('/', 1)[-1])

    monkeypatch.setattr(env_management.shutil, 'which', _which)

    manager = env_management._resolve_host_env_manager(  # noqa: SLF001
        contract,
        override='~/.pixi/bin/pixi',
    )

    assert manager == '/usr/local/bin/pixi'


def test_resolve_host_env_manager_rejects_noncanonical_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    contract = _contract(tmp_path)

    def _which(name: str) -> str:
        return f'/usr/bin/{name}'

    monkeypatch.setattr(env_management.shutil, 'which', _which)

    try:
        env_management._resolve_host_env_manager(contract, override='conda')  # noqa: SLF001
    except RuntimeError as exc:
        assert 'violates the tracked contract' in str(exc)
    else:
        raise AssertionError('Expected non-pixi override to fail')


def test_doctor_host_env_reports_forbidden_local_env_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    contract = _contract(tmp_path)
    _write_manifest_and_lock(contract)
    _write_root_command(contract)
    (tmp_path / '.venv').mkdir(parents=True, exist_ok=True)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(env_management, 'host_env_lock', _noop_lock)

    status = env_management.doctor_host_env(tmp_path)

    assert status.ready is False
    assert any('deprecated repo-local env path' in issue for issue in status.issues)


def test_apply_host_env_syncs_requirements_after_python_is_ready(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    contract = _contract(tmp_path)
    _write_manifest_and_lock(contract)
    _write_root_command(contract)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    captured = {}
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(env_management, 'host_env_lock', _noop_lock)
    monkeypatch.setattr(
        env_management,
        '_resolve_host_env_manager',
        lambda *_args, **_kwargs: str(tmp_path / '.pixi' / 'bin' / 'pixi'),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_python_state',
        lambda *_args, **_kwargs: (
            str(tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'),
            '3.12.8',
            (),
        ),
    )

    def _fake_requirements_state(**kwargs: object) -> object:
        captured.update(kwargs)
        return True, ()

    monkeypatch.setattr(
        env_management,
        'resolve_host_env_requirements_state',
        lambda contract, **kwargs: _fake_requirements_state(contract=contract, **kwargs),
    )

    status = env_management.apply_host_env(tmp_path)

    assert status.ready is True
    assert status.requirements_synced is True
    assert status.command_ready is True
    assert Path(status.command_path).is_file()
    assert str(contract.root) in Path(status.command_path).read_text(encoding='utf-8')
    if os.name != 'nt':
        assert Path(status.command_path).stat().st_mode & 0o111 != 0
    assert captured['contract'] == contract
    assert captured['sync_requirements'] is True
    assert captured['require_requirements_sync'] is True


def test_ensure_host_env_python_syncs_requirements(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    contract = _contract(tmp_path)
    _write_manifest_and_lock(contract)
    _write_root_command(contract)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    captured = {}
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(env_management, 'host_env_lock', _noop_lock)
    monkeypatch.setattr(
        env_management,
        '_resolve_host_env_manager',
        lambda *_args, **_kwargs: str(tmp_path / '.pixi' / 'bin' / 'pixi'),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_python_state',
        lambda *_args, **_kwargs: (
            str(tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'),
            '3.12.8',
            (),
        ),
    )

    def _fake_requirements_state(**kwargs: object) -> object:
        captured.update(kwargs)
        return True, ()

    monkeypatch.setattr(
        env_management,
        'resolve_host_env_requirements_state',
        lambda contract, **kwargs: _fake_requirements_state(contract=contract, **kwargs),
    )

    status = env_management.ensure_host_env_python(tmp_path)

    assert status.ready is True
    assert status.requirements_synced is True
    assert status.command_ready is True
    assert captured['sync_requirements'] is True
    assert captured['require_requirements_sync'] is True


def test_doctor_host_env_reports_missing_command_shim(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    _write_manifest_and_lock(contract)
    _write_root_command(contract)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(env_management, 'host_env_lock', _noop_lock)
    monkeypatch.setattr(
        env_management,
        '_resolve_host_env_manager',
        lambda *_args, **_kwargs: str(tmp_path / '.pixi' / 'bin' / 'pixi'),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_python_state',
        lambda *_args, **_kwargs: (
            str(tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'),
            '3.12.8',
            (),
        ),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_requirements_state',
        lambda *_args, **_kwargs: (True, ()),
    )

    status = env_management.doctor_host_env(tmp_path)

    assert status.ready is False
    assert status.command_ready is False
    assert any('command shim is missing or stale' in issue for issue in status.issues)


def test_doctor_host_env_accepts_current_command_shim(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    _write_manifest_and_lock(contract)
    _write_root_command(contract)
    command_path = _write_current_command_shim(contract)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(env_management, 'host_env_lock', _noop_lock)
    monkeypatch.setattr(
        env_management,
        '_resolve_host_env_manager',
        lambda *_args, **_kwargs: str(tmp_path / '.pixi' / 'bin' / 'pixi'),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_python_state',
        lambda *_args, **_kwargs: (
            str(tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'),
            '3.12.8',
            (),
        ),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_requirements_state',
        lambda *_args, **_kwargs: (True, ()),
    )

    status = env_management.doctor_host_env(tmp_path)

    assert status.ready is True
    assert status.command_ready is True
    assert status.command_path == str(command_path)


def test_doctor_host_env_requires_current_requirements_sync_proof(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    _write_manifest_and_lock(contract)
    _write_root_command(contract)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(env_management, 'host_env_lock', _noop_lock)
    monkeypatch.setattr(
        env_management,
        '_resolve_host_env_manager',
        lambda *_args, **_kwargs: str(tmp_path / '.pixi' / 'bin' / 'pixi'),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_python_state',
        lambda *_args, **_kwargs: (
            str(tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'),
            '3.12.8',
            (),
        ),
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_requirements_state',
        lambda *_args, **_kwargs: (False, ('requirements are not converged',)),
    )

    status = env_management.doctor_host_env(tmp_path)

    assert status.ready is False
    assert status.requirements_synced is False
    assert any('requirements are not converged' in issue for issue in status.issues)


def test_host_env_lock_is_reentrant_for_nested_calls(tmp_path: Path) -> None:
    contract = _contract(tmp_path)
    lock_path = (
        contract.manifest_path.parent / '.pixi' / 'host_env' / 'locks' / f'{contract.env_name}.lock'
    )

    with env_lock.host_env_lock(contract), env_lock.host_env_lock(contract):
        assert lock_path.exists()

    assert not lock_path.exists()


def test_emit_host_env_status_reports_issues(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    contract = _contract(tmp_path)
    status = HostEnvStatus(
        contract=contract,
        manager='pixi',
        ready=False,
        env_exists=False,
        python_path='',
        python_version='',
        requirements_path='',
        requirements_synced=False,
        sync_proof_path='',
        requirements_hash='',
        command_path='',
        command_ready=False,
        issues=('boom',),
    )

    code = emit_host_env_status(status)

    assert code == 1
    captured = capsys.readouterr()
    assert 'status=not-ready' in captured.out
    assert 'command_status=not-ready' in captured.out
    assert 'boom' in captured.err
