"""Tests for di_effect_tooling.repo.env_management."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.env_interpreter as env_interpreter
import di_effect_tooling.repo.env_lock as env_lock
import di_effect_tooling.repo.env_management as env_management
from di_effect_tooling.repo.env_contract import HostEnvContract

# ============================================================================
# Helpers
# ============================================================================


def _contract(tmp_path: Path) -> HostEnvContract:
    return HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml',
        requirements_group='dev',
        manager_candidates=('micromamba', 'conda'),
        forbidden_local_env_paths=(tmp_path / '.venv',),
    )


def _write_fake_python(tmp_path: Path) -> str:
    python_path = tmp_path / 'envs' / 'di-effect' / 'bin' / 'python'
    python_path.parent.mkdir(parents=True, exist_ok=True)
    python_path.write_text('#!/usr/bin/env python3\n', encoding='utf-8')
    return str(python_path)


# ============================================================================
# Tests
# ============================================================================


def test_resolve_host_env_manager_prefers_explicit_override(monkeypatch, tmp_path: Path):
    contract = _contract(tmp_path)

    def _which(name: str) -> str:
        return '/usr/bin/{0}'.format(name)

    monkeypatch.setattr(env_management.shutil, 'which', _which)

    manager = env_management._resolve_host_env_manager(contract, override='conda')  # noqa: SLF001

    assert manager == 'conda'


def test_doctor_host_env_reports_forbidden_local_env_path(monkeypatch, tmp_path: Path):
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    (tmp_path / '.venv').mkdir(parents=True, exist_ok=True)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        env_lock,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(
        env_management, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        env_interpreter,
        'resolve_host_env_python_state',
        lambda *args, **kwargs: ('', '', []),
    )

    status = env_management.doctor_host_env(tmp_path)

    assert status.ready is False
    assert any('deprecated repo-local env path' in issue for issue in status.issues)


def test_apply_host_env_creates_missing_env_and_installs_requirements(monkeypatch, tmp_path: Path):
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    python_path = _write_fake_python(tmp_path)
    commands = []
    python_paths = iter(('', python_path))
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        env_lock,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(env_lock, '_host_env_state_root', lambda: tmp_path / '.state')
    monkeypatch.setattr(
        env_management, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        env_interpreter,
        'query_env_python_path',
        lambda *_args, **_kwargs: next(python_paths),
    )
    monkeypatch.setattr(env_interpreter, 'query_python_version', lambda *_args, **_kwargs: '3.12.8')

    def _mock_run(command, cwd):
        commands.append(list(command))

    monkeypatch.setattr(env_management, 'run_checked', _mock_run)
    monkeypatch.setattr(env_interpreter, 'run_checked', _mock_run)

    status = env_management.apply_host_env(tmp_path)

    assert status.ready is True
    assert status.requirements_synced is True
    assert Path(status.sync_proof_path).is_file()
    assert commands[0][0:5] == ['conda', 'env', 'create', '--yes', '--name']
    assert commands[1][0:3] == [
        python_path,
        '-m',
        'scripts.env.install_requirements',
    ]


def test_ensure_host_env_python_creates_missing_env_without_syncing_requirements(
    monkeypatch,
    tmp_path: Path,
):
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    python_path = _write_fake_python(tmp_path)
    commands = []
    python_paths = iter(('', python_path))
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        env_lock,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(env_lock, '_host_env_state_root', lambda: tmp_path / '.state')
    monkeypatch.setattr(
        env_management, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        env_interpreter,
        'query_env_python_path',
        lambda *_args, **_kwargs: next(python_paths),
    )
    monkeypatch.setattr(env_interpreter, 'query_python_version', lambda *_args, **_kwargs: '3.12.8')

    def _mock_run(command, cwd):
        commands.append(list(command))

    monkeypatch.setattr(env_management, 'run_checked', _mock_run)
    monkeypatch.setattr(env_interpreter, 'run_checked', _mock_run)

    status = env_management.ensure_host_env_python(tmp_path)

    assert status.ready is True
    assert status.requirements_synced is False
    assert commands == [
        [
            'conda',
            'env',
            'create',
            '--yes',
            '--name',
            'di-effect',
            '--file',
            str(contract.environment_file),
        ]
    ]


def test_ensure_host_env_python_repairs_python_without_syncing_requirements(
    monkeypatch,
    tmp_path: Path,
):
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    python_path = _write_fake_python(tmp_path)
    commands = []
    python_versions = iter(('3.11.9', '3.12.8'))
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        env_lock,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(env_lock, '_host_env_state_root', lambda: tmp_path / '.state')
    monkeypatch.setattr(
        env_management, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        env_interpreter,
        'query_env_python_path',
        lambda *_args, **_kwargs: python_path,
    )
    monkeypatch.setattr(
        env_interpreter,
        'query_python_version',
        lambda *_args, **_kwargs: next(python_versions),
    )

    def _mock_run(command, cwd):
        commands.append(list(command))

    monkeypatch.setattr(env_management, 'run_checked', _mock_run)
    monkeypatch.setattr(env_interpreter, 'run_checked', _mock_run)

    status = env_management.ensure_host_env_python(tmp_path)

    assert status.ready is True
    assert status.requirements_synced is False
    assert commands == [
        [
            'conda',
            'install',
            '--yes',
            '--name',
            'di-effect',
            'pip',
            'python=3.12',
        ]
    ]


def test_doctor_host_env_requires_current_requirements_sync_proof(
    monkeypatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    python_path = _write_fake_python(tmp_path)
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        env_lock,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(env_lock, '_host_env_state_root', lambda: tmp_path / '.state')
    monkeypatch.setattr(
        env_management, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        env_management,
        'resolve_host_env_python_state',
        lambda *args, **kwargs: (python_path, '3.12.8', []),
    )

    status = env_management.doctor_host_env(tmp_path)

    assert status.ready is False
    assert status.requirements_synced is False
    assert any('requirements are not converged' in issue for issue in status.issues)


def test_doctor_host_env_accepts_shared_requirements_sync_proof(
    monkeypatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    python_path = _write_fake_python(tmp_path)
    commands = []
    monkeypatch.setattr(env_management, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        env_lock,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(env_lock, '_host_env_state_root', lambda: tmp_path / '.state')
    monkeypatch.setattr(
        env_management, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        env_interpreter,
        'query_env_python_path',
        lambda *_args, **_kwargs: python_path,
    )
    monkeypatch.setattr(env_interpreter, 'query_python_version', lambda *_args, **_kwargs: '3.12.8')

    def _mock_run(command, cwd):
        commands.append(list(command))

    monkeypatch.setattr(env_management, 'run_checked', _mock_run)
    monkeypatch.setattr(env_interpreter, 'run_checked', _mock_run)

    apply_status = env_management.apply_host_env(tmp_path)
    doctor_status = env_management.doctor_host_env(tmp_path)

    assert apply_status.ready is True
    assert apply_status.requirements_synced is True
    assert doctor_status.ready is True
    assert doctor_status.requirements_synced is True
    assert commands == [
        [
            python_path,
            '-m',
            'scripts.env.install_requirements',
            '--group',
            'dev',
            '--require-lock',
            '--python',
            python_path,
        ]
    ]


def test_host_env_lock_is_reentrant_for_nested_doctor_calls(monkeypatch, tmp_path: Path) -> None:
    contract = _contract(tmp_path)
    lock_path = tmp_path / '.locks' / 'host-env.lock'
    monkeypatch.setattr(env_lock, '_host_env_lock_path', lambda _contract: lock_path)

    with env_lock.host_env_lock(contract), env_lock.host_env_lock(contract):
        assert lock_path.exists()

    assert not lock_path.exists()


def test_emit_host_env_status_reports_issues(capsys, tmp_path: Path) -> None:
    contract = _contract(tmp_path)
    status = env_management.HostEnvStatus(
        contract=contract,
        manager='conda',
        ready=False,
        env_exists=False,
        python_path='',
        python_version='',
        requirements_path='',
        requirements_synced=False,
        sync_proof_path='',
        requirements_hash='',
        issues=('boom',),
    )

    code = env_management.emit_host_env_status(status)

    assert code == 1
    captured = capsys.readouterr()
    assert 'status=not-ready' in captured.out
    assert 'boom' in captured.err
