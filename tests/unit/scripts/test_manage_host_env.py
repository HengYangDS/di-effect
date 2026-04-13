"""Tests for scripts.env.manage_host_env."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from di_effect_stdlib.config.loaders.files import write_toml_text
from di_effect_stdlib.io.text import write_text
from scripts.env import manage_host_env

# ============================================================================
# Helpers
# ============================================================================


def _mark_repo_root(root: Path) -> None:
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    write_toml_text(root / 'pyproject.toml', '[project]\nname = "tmp-repo"\nversion = "0.0.0"\n')


# ============================================================================
# Tests
# ============================================================================


def test_main_doctor_runs(tmp_path: Path, capsys, monkeypatch) -> None:
    _mark_repo_root(tmp_path)

    # We need to mock the underlying engine to avoid actual conda/pip calls
    from di_effect_tooling.repo import env_management
    from di_effect_tooling.repo.env_contract import HostEnvContract

    contract = HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=tmp_path / 'environment.yml',
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )

    status = env_management.HostEnvStatus(
        contract=contract,
        manager='conda',
        ready=True,
        env_exists=True,
        python_path='/fake/python',
        python_version='3.12.0',
        requirements_path='fake.lock',
        requirements_synced=True,
        sync_proof_path='proof.json',
        requirements_hash='abc',
        issues=(),
    )

    monkeypatch.setattr(env_management, 'doctor_host_env', lambda *args, **kwargs: status)

    orig_argv = sys.argv
    sys.argv = ['manage_host_env', 'doctor', '--repo-root', str(tmp_path)]
    try:
        code = manage_host_env.main()
    finally:
        sys.argv = orig_argv

    assert code == 0
    captured = capsys.readouterr()
    assert 'status=ready' in captured.out
