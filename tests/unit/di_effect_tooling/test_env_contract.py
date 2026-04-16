"""Tests for di_effect_tooling.repo.env_contract."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path

import di_effect_tooling.repo.env_contract as module
from di_effect_stdlib.config.loaders.files import write_toml_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Tests
# ============================================================================


def test_load_host_env_contract_reads_tracked_policy(tmp_path: Path) -> None:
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

    contract = module.load_host_env_contract(tmp_path)

    assert contract.env_name == 'di-effect'
    assert contract.python_version == '3.12'
    assert contract.manager_candidates == ('conda',)
    assert contract.environment_file == environment_file.resolve()
    assert contract.forbidden_local_env_paths == (
        (tmp_path / '.venv').resolve(),
        (tmp_path / 'var' / 'venvs' / 'dev').resolve(),
    )


def test_load_conda_environment_baseline_reads_name_and_python(tmp_path: Path) -> None:
    env_file = tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml'
    env_file.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        env_file,
        'name: di-effect\nchannels:\n- conda-forge\ndependencies:\n- python=3.12\n',
    )
    contract = module.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=env_file,
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )

    baseline = module.load_conda_environment_baseline(contract)

    assert baseline.name == 'di-effect'
    assert baseline.python_version == '3.12'


def test_default_ide_sdk_name_uses_env_name_and_python(tmp_path: Path) -> None:
    contract = module.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml',
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )

    assert module.default_ide_sdk_name(contract) == 'Python 3.12 (di-effect)'


def test_import_does_not_require_stdlib_extension_modules() -> None:
    root = Path(__file__).resolve().parents[3]
    tooling_src = root / 'packages' / 'di-effect-tooling' / 'src'
    code = '\n'.join(
        (
            'import importlib.abc',
            'import sys',
            '',
            f'sys.path.insert(0, {str(tooling_src)!r})',
            '',
            'class _BlockOptionalRuntime(importlib.abc.MetaPathFinder):',
            '    def find_spec(self, fullname, path=None, target=None):',
            '        blocked = (',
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
            'import di_effect_tooling.repo.env_contract as module',
            'print(module.normalize_python_minor("3.12.9"))',
        )
    )

    result = subprocess.run(
        [sys.executable, '-c', code],
        cwd=root,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == '3.12'
