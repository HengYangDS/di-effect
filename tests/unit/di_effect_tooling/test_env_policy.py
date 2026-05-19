"""Tests for di_effect_tooling.repo.host_env.contract."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import di_effect_tooling.repo.host_env.contract as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_text
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _write_pixi_manifest(path: Path) -> None:
    path.write_text(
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


def _write_pixi_feature_manifest(path: Path) -> None:
    path.write_text(
        """
[project]
name = "di-effect"
channels = ["conda-forge"]
platforms = ["osx-arm64"]

[feature.host.dependencies]
python = "3.12.*"
pip = "*"

[environments]
default = { features = ["host"], no-default-feature = true }
di-effect = { features = ["host"], no-default-feature = true }
""".strip()
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_load_host_env_contract_reads_tracked_policy(tmp_path: Path) -> None:
    policy_dir = tmp_path / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = tmp_path / 'pixi.toml'
    _write_pixi_manifest(manifest_path)
    write_toml_text(
        policy_dir / 'host_env.toml',
        """
[host_env]
manager = "pixi"
manifest_path = "pixi.toml"
environment = "di-effect"
requirements_group = "dev"
forbidden_local_env_paths = [".venv", "var/venv", "var/venvs/dev"]
allowed_repo_root_uv_tool_commands = ["uvx", "uv tool", "uv pip sync"]
forbidden_repo_root_uv_project_commands = ["uv run", "uv lock"]
""".strip()
        + '\n',
    )

    contract = module.load_host_env_contract(tmp_path)

    assert contract.manager == 'pixi'
    assert contract.workspace_name == 'di-effect'
    assert contract.env_name == 'di-effect'
    assert contract.python_version == '3.12'
    assert contract.manifest_path == manifest_path.resolve()
    assert contract.lock_path == (tmp_path / 'pixi.lock').resolve()
    assert contract.forbidden_local_env_paths == (
        (tmp_path / '.venv').resolve(),
        (tmp_path / 'var' / 'venv').resolve(),
        (tmp_path / 'var' / 'venvs' / 'dev').resolve(),
    )
    assert contract.allowed_repo_root_uv_tool_commands == ('uvx', 'uv tool', 'uv pip sync')
    assert contract.forbidden_repo_root_uv_project_commands == ('uv run', 'uv lock')


def test_load_pixi_environment_baseline_reads_workspace_env_and_python(tmp_path: Path) -> None:
    manifest_path = tmp_path / 'pixi.toml'
    _write_pixi_manifest(manifest_path)
    contract = module.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=manifest_path,
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(),
    )

    baseline = module.load_pixi_environment_baseline(contract)

    assert baseline.workspace_name == 'di-effect'
    assert baseline.environment_names == ('default', 'di-effect')
    assert baseline.python_version == '3.12'


def test_load_host_env_contract_reads_feature_selected_python_version(tmp_path: Path) -> None:
    policy_dir = tmp_path / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = tmp_path / 'pixi.toml'
    _write_pixi_feature_manifest(manifest_path)
    write_toml_text(
        policy_dir / 'host_env.toml',
        """
[host_env]
manager = "pixi"
manifest_path = "pixi.toml"
environment = "di-effect"
requirements_group = "dev"
""".strip()
        + '\n',
    )

    contract = module.load_host_env_contract(tmp_path)

    assert contract.workspace_name == 'di-effect'
    assert contract.env_name == 'di-effect'
    assert contract.python_version == '3.12'


def test_load_pixi_environment_baseline_supports_feature_manifests(tmp_path: Path) -> None:
    manifest_path = tmp_path / 'pixi.toml'
    _write_pixi_feature_manifest(manifest_path)
    contract = module.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=manifest_path,
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(),
    )

    baseline = module.load_pixi_environment_baseline(contract)

    assert baseline.workspace_name == 'di-effect'
    assert baseline.environment_names == ('default', 'di-effect')
    assert baseline.python_version == '3.12'


def test_default_ide_sdk_name_uses_workspace_name_and_python(tmp_path: Path) -> None:
    contract = module.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=tmp_path / 'pixi.toml',
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(),
    )

    assert module.default_ide_sdk_name(contract) == 'Python 3.12 (di-effect)'


def test_host_env_contract_defaults_repo_root_uv_command_policy(tmp_path: Path) -> None:
    contract = module.HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=tmp_path / 'pixi.toml',
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(),
    )

    assert contract.allowed_repo_root_uv_tool_commands == (
        'uvx',
        'uv tool',
        'uv pip compile',
        'uv pip sync',
        'uv pip install',
    )
    assert contract.forbidden_repo_root_uv_project_commands == (
        'uv run',
        'uv sync',
        'uv lock',
        'uv add',
        'uv remove',
        'uv venv',
    )


def test_repo_host_env_contract_forbids_retired_var_venv_alias() -> None:
    contract = module.load_host_env_contract(repo_root())
    relative_paths = tuple(
        path.relative_to(contract.root).as_posix() for path in contract.forbidden_local_env_paths
    )

    assert 'var/venv' in relative_paths


def test_import_does_not_require_stdlib_extension_modules() -> None:
    root = repository_root()
    compat_src = root / 'packages' / 'di-effect-foundation' / 'src'
    tooling_src = root / 'packages' / 'di-effect-tooling' / 'src'
    code = '\n'.join(
        (
            'import importlib.abc',
            'import sys',
            '',
            f'sys.path.insert(0, {str(compat_src)!r})',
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
            'import di_effect_tooling.repo.host_env.contract as module',
            'print(module.normalize_python_minor("3.12.*"))',
        )
    )

    result = run_command(
        [sys.executable, '-c', code],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == '3.12'
