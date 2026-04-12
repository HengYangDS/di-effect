"""Tests for scripts.env.manage_host_env."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.env import manage_host_env
from scripts.env.host_env_contract import HostEnvContract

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


# ============================================================================
# Tests
# ============================================================================


def test_resolve_host_env_manager_prefers_explicit_override(monkeypatch, tmp_path: Path):
    contract = _contract(tmp_path)

    def _which(name: str) -> str:
        return '/usr/bin/{0}'.format(name)

    monkeypatch.setattr(manage_host_env.shutil, 'which', _which)

    manager = manage_host_env._resolve_host_env_manager(contract, override='conda')  # noqa: SLF001

    assert manager == 'conda'


def test_doctor_host_env_reports_forbidden_local_env_path(monkeypatch, tmp_path: Path):
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    (tmp_path / '.venv').mkdir(parents=True, exist_ok=True)
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    monkeypatch.setattr(manage_host_env, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        manage_host_env,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(
        manage_host_env, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(manage_host_env, '_query_env_python_path', lambda *_args, **_kwargs: '')

    status = manage_host_env._doctor_host_env(tmp_path)  # noqa: SLF001

    assert status.ready is False
    assert any('deprecated repo-local env path' in issue for issue in status.issues)


def test_apply_host_env_creates_missing_env_and_installs_requirements(monkeypatch, tmp_path: Path):
    contract = _contract(tmp_path)
    contract.environment_file.parent.mkdir(parents=True, exist_ok=True)
    contract.environment_file.write_text('name: di-effect\n- python=3.12\n', encoding='utf-8')
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')
    commands = []
    python_paths = iter(('', '/envs/di-effect/bin/python'))
    monkeypatch.setattr(manage_host_env, 'load_host_env_contract', lambda root=None: contract)
    monkeypatch.setattr(
        manage_host_env,
        '_host_env_lock_path',
        lambda _contract: tmp_path / '.locks' / 'host-env.lock',
    )
    monkeypatch.setattr(
        manage_host_env, '_resolve_host_env_manager', lambda *_args, **_kwargs: 'conda'
    )
    monkeypatch.setattr(
        manage_host_env,
        '_query_env_python_path',
        lambda *_args, **_kwargs: next(python_paths),
    )
    monkeypatch.setattr(
        manage_host_env, '_query_python_version', lambda *_args, **_kwargs: '3.12.8'
    )
    monkeypatch.setattr(
        manage_host_env,
        '_run_checked',
        lambda command, cwd: commands.append(list(command)),
    )
    monkeypatch.setattr(
        manage_host_env,
        '_doctor_host_env',
        lambda root=None, manager_override='': manage_host_env.HostEnvStatus(
            contract=contract,
            manager='conda',
            ready=True,
            env_exists=True,
            python_path='/envs/di-effect/bin/python',
            python_version='3.12.8',
            requirements_path=str(requirements_dir / 'requirements-dev.lock'),
            issues=(),
        ),
    )

    status = manage_host_env._apply_host_env(tmp_path)  # noqa: SLF001

    assert status.ready is True
    assert commands[0][0:5] == ['conda', 'env', 'create', '--yes', '--name']
    assert commands[1][0:3] == [
        '/envs/di-effect/bin/python',
        '-m',
        'scripts.env.install_requirements',
    ]


def test_host_env_lock_is_reentrant_for_nested_doctor_calls(monkeypatch, tmp_path: Path) -> None:
    contract = _contract(tmp_path)
    lock_path = tmp_path / '.locks' / 'host-env.lock'
    monkeypatch.setattr(manage_host_env, '_host_env_lock_path', lambda _contract: lock_path)

    with manage_host_env._host_env_lock(contract), manage_host_env._host_env_lock(contract):  # noqa: SLF001
        assert lock_path.exists()

    assert not lock_path.exists()
