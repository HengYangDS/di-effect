"""Tests for scripts.env.host_env_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.files import write_toml_text
from di_effect_stdlib.io.text import write_text
from scripts.env import host_env_contract

# ============================================================================
# Tests
# ============================================================================


def test_load_host_env_contract_reads_tracked_policy(tmp_path: Path):
    policy_dir = tmp_path / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    environment_file = tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml'
    environment_file.parent.mkdir(parents=True, exist_ok=True)
    write_text(environment_file, 'name: di-effect\n- python=3.12\n')
    write_toml_text(
        policy_dir / 'host_env.toml',
        """
[host_env]
name = "di-effect"
python = "3.12"
environment_file = ".config/tooling/conda/environment.yml"
requirements_group = "dev"
manager_candidates = ["conda"]
forbidden_local_env_paths = [".venv", "var/venvs/dev"]
""".strip()
        + '\n',
    )

    contract = host_env_contract.load_host_env_contract(tmp_path)

    assert contract.env_name == 'di-effect'
    assert contract.python_version == '3.12'
    assert contract.manager_candidates == ('conda',)
    assert contract.environment_file == environment_file.resolve()
    assert contract.forbidden_local_env_paths == (
        (tmp_path / '.venv').resolve(),
        (tmp_path / 'var' / 'venvs' / 'dev').resolve(),
    )


def test_load_conda_environment_baseline_reads_name_and_python(tmp_path: Path):
    env_file = tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml'
    write_text(
        env_file,
        'name: di-effect\nchannels:\n- conda-forge\ndependencies:\n- python=3.12\n',
        ensure_parent=True,
    )
    contract = host_env_contract.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=env_file,
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )

    baseline = host_env_contract.load_conda_environment_baseline(contract)

    assert baseline.name == 'di-effect'
    assert baseline.python_version == '3.12'


def test_default_ide_sdk_name_uses_env_name_and_python(tmp_path: Path):
    contract = host_env_contract.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml',
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )

    assert host_env_contract.default_ide_sdk_name(contract) == 'Python 3.12 (di-effect)'
