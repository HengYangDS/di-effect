"""Tests for scripts.env.manage_host_env."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path

from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_management import HostEnvStatus
from scripts.env import manage_host_env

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
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )


def _ready_status(tmp_path: Path) -> HostEnvStatus:
    contract = _contract(tmp_path)
    return HostEnvStatus(
        contract=contract,
        manager='conda',
        ready=True,
        env_exists=True,
        python_path='/envs/di-effect/bin/python',
        python_version='3.12.8',
        requirements_path=str(tmp_path / '.config' / 'requirements' / 'requirements-dev.lock'),
        requirements_synced=True,
        sync_proof_path=str(tmp_path / '.state' / 'host-env' / 'dev.json'),
        requirements_hash='abc123',
        issues=(),
    )


def _mark_repo_root(root: Path) -> None:
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / 'pyproject.toml').write_text('[project]\nname = "tmp-repo"\nversion = "0.0.0"\n')


# ============================================================================
# Tests
# ============================================================================


def test_apply_cli_delegates_to_canonical_owner(monkeypatch, tmp_path: Path) -> None:
    _mark_repo_root(tmp_path)
    status = _ready_status(tmp_path)
    calls = {}

    def _fake_apply(root, manager_override=''):
        calls['root'] = root
        calls['manager_override'] = manager_override
        return status

    def _fake_emit(resolved_status):
        calls['status'] = resolved_status
        return 19

    monkeypatch.setattr(manage_host_env, 'apply_host_env', _fake_apply)
    monkeypatch.setattr(manage_host_env, 'emit_host_env_status', _fake_emit)

    code = manage_host_env.apply_cli(
        repo_root=str(tmp_path),
        manager='conda',
        config_path='ignored.toml',
        config_section='host.env',
        log_json=True,
    )

    assert code == 19
    assert calls['root'] == tmp_path.resolve()
    assert calls['manager_override'] == 'conda'
    assert calls['status'] == status


def test_python_cli_prints_path_when_ready(monkeypatch, capsys, tmp_path: Path) -> None:
    status = _ready_status(tmp_path)
    monkeypatch.setattr(manage_host_env, 'doctor_host_env', lambda *_args, **_kwargs: status)

    code = manage_host_env.python_cli(repo_root=str(tmp_path))

    assert code == 0
    assert capsys.readouterr().out.strip() == '/envs/di-effect/bin/python'


def test_python_cli_emits_status_when_not_ready(monkeypatch, tmp_path: Path) -> None:
    status = HostEnvStatus(
        contract=_contract(tmp_path),
        manager='',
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
    calls = {}
    monkeypatch.setattr(
        manage_host_env,
        'ensure_host_env_python',
        lambda *_args, **_kwargs: status,
    )
    def _fake_emit(resolved_status):
        calls['status'] = resolved_status
        return 7

    monkeypatch.setattr(manage_host_env, 'emit_host_env_status', _fake_emit)

    code = manage_host_env.python_cli(repo_root=str(tmp_path), ensure=True)

    assert code == 7
    assert calls['status'] == status


def test_python_cli_ensure_uses_lightweight_ensure_owner(monkeypatch, capsys, tmp_path: Path) -> None:
    _mark_repo_root(tmp_path)
    status = _ready_status(tmp_path)
    calls = {'apply_called': False}

    def _fake_ensure(root, manager_override=''):
        calls['root'] = root
        calls['manager_override'] = manager_override
        return status

    def _unexpected_apply(*_args, **_kwargs):
        calls['apply_called'] = True
        raise AssertionError('python --ensure must not call apply_host_env')

    monkeypatch.setattr(manage_host_env, 'ensure_host_env_python', _fake_ensure)
    monkeypatch.setattr(manage_host_env, 'apply_host_env', _unexpected_apply)

    code = manage_host_env.python_cli(repo_root=str(tmp_path), manager='conda', ensure=True)

    assert code == 0
    assert calls['root'] == tmp_path.resolve()
    assert calls['manager_override'] == 'conda'
    assert calls['apply_called'] is False
    assert capsys.readouterr().out.strip() == '/envs/di-effect/bin/python'


def test_main_runs_without_cli_runtime_imports_or_optional_runtime(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[3]
    repo_root = tmp_path / 'repo'
    _mark_repo_root(repo_root)
    (repo_root / '.config' / 'tooling' / 'repo').mkdir(parents=True, exist_ok=True)
    (repo_root / '.config' / 'tooling' / 'conda').mkdir(parents=True, exist_ok=True)
    (repo_root / '.config' / 'requirements').mkdir(parents=True, exist_ok=True)
    (repo_root / '.config' / 'tooling' / 'repo' / 'host_env.toml').write_text(
        """
[host_env]
name = "di-effect"
python = "3.12"
environment_file = ".config/tooling/conda/environment.yml"
requirements_group = "dev"
manager_candidates = ["missing-manager"]
forbidden_local_env_paths = []
""".strip()
        + '\n',
        encoding='utf-8',
    )
    (repo_root / '.config' / 'tooling' / 'conda' / 'environment.yml').write_text(
        'name: di-effect\n- python=3.12\n',
        encoding='utf-8',
    )
    (repo_root / '.config' / 'requirements' / 'requirements-dev.lock').write_text(
        'lock\n',
        encoding='utf-8',
    )
    code = '\n'.join(
        (
            'import importlib.abc',
            'import sys',
            '',
            'class _BlockOptionalRuntime(importlib.abc.MetaPathFinder):',
            '    def find_spec(self, fullname, path=None, target=None):',
            '        blocked = (',
            '            fullname == "di_effect_tooling.cli",',
            '            fullname.startswith("di_effect_tooling.cli."),',
            '            fullname == "click",',
            '            fullname.startswith("click."),',
            '            fullname == "typer",',
            '            fullname.startswith("typer."),',
            '            fullname == "di_effect_stdlib",',
            '            fullname.startswith("di_effect_stdlib."),',
            '            fullname == "lazy_object_proxy",',
            '            fullname.startswith("lazy_object_proxy."),',
            '        )',
            '        if any(blocked):',
            '            raise ModuleNotFoundError(fullname)',
            '        return None',
            '',
            'sys.meta_path.insert(0, _BlockOptionalRuntime())',
            'from scripts.env import manage_host_env as module',
            'raise SystemExit(',
            '    module.main([',
            '        "doctor",',
            '        "--repo-root",',
            f'        {str(repo_root)!r},',
            '        "--config",',
            '        "ignored.toml",',
            '        "--config-section",',
            '        "host.env",',
            '        "--log-json",',
            '    ])',
            ')',
        )
    )

    result = subprocess.run(
        [sys.executable, '-c', code],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert 'status=not-ready' in result.stdout
    assert 'No supported host env manager found.' in result.stderr
