"""Tests for module dependency contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_tooling.repo.module_dependency_contracts_policy as module
import di_effect_tooling.repo.root as root_module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _policy_text() -> str:
    return (
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                '',
                '[contracts]',
                'module_asset_kind = "Module"',
                'assembly_asset_kind = "Assembly"',
                '',
                '[[module_scope]]',
                'module_scope_id = "mod:di-effect-demo.core"',
                'module_scope = "di-effect-demo.core"',
                'assembly_id = "pkg:di-effect-demo"',
                'assembly = "di-effect-demo"',
                'owned_paths = ["packages/di-effect-demo/src/di_effect_demo/core/"]',
                'allowed_dependency_ids = ["mod:di-effect-demo.shared"]',
                '',
                '[[module_scope]]',
                'module_scope_id = "mod:di-effect-demo.shared"',
                'module_scope = "di-effect-demo.shared"',
                'assembly_id = "pkg:di-effect-demo"',
                'assembly = "di-effect-demo"',
                'owned_paths = ["packages/di-effect-demo/src/di_effect_demo/shared.py"]',
                'allowed_dependency_ids = []',
            ]
        )
        + '\n'
    )


# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert module.MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND == 'Module'
    assert module.MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND == 'Assembly'
    assert (
        'mod:di-effect-tooling.mcp.runtime'
        in module.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY['di-effect-tooling']
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.mcp.runtime'
    ] == (
        'mod:di-effect-tooling.config',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.support',
        'mod:di-effect-tooling.work_tracking',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.mcp.servers'
    ] == (
        'mod:di-effect-tooling.cli',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.policy',
        'mod:di-effect-tooling.repo.support',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.worktree'
    ] == (
        'mod:di-effect-tooling.git',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.naming',
        'mod:di-effect-tooling.repo.support',
        'mod:di-effect-tooling.repo.worktree_base',
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/runbook_registry_inventory.py'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID['mod:di-effect-tooling.repo.policy']
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/worktree_runtime.py'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID['mod:di-effect-tooling.repo.worktree']
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    (tmp_path / 'packages' / 'di-effect-demo' / 'src' / 'di_effect_demo' / 'core').mkdir(
        parents=True,
        exist_ok=True,
    )
    (tmp_path / 'packages' / 'di-effect-demo' / 'src' / 'di_effect_demo' / 'shared.py').write_text(
        'VALUE = 1\n',
        encoding='utf-8',
    )
    policy_path = tmp_path / 'module_dependency_contracts.toml'
    write_toml_mapping_text_file(policy_path, _policy_text())

    original_repo_root = root_module.repo_root
    monkeypatch.setenv('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    monkeypatch.setattr(root_module, 'repo_root', lambda: tmp_path)
    reloaded = importlib.reload(module)
    try:
        assert reloaded.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY == {
            'di-effect-demo': (
                'mod:di-effect-demo.core',
                'mod:di-effect-demo.shared',
            )
        }
        assert reloaded.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID['mod:di-effect-demo.core'] == (
            'packages/di-effect-demo/src/di_effect_demo/core/',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH', raising=False)
        monkeypatch.setattr(root_module, 'repo_root', original_repo_root)
        importlib.reload(reloaded)


def test_policy_rejects_cross_assembly_targets(monkeypatch, tmp_path):
    (tmp_path / 'packages' / 'di-effect-demo' / 'src' / 'di_effect_demo' / 'core').mkdir(
        parents=True,
        exist_ok=True,
    )
<<<<<<< HEAD
    (tmp_path / 'packages' / 'di-effect-other' / 'src' / 'di_effect_other' / 'shared.py').parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    (tmp_path / 'packages' / 'di-effect-other' / 'src' / 'di_effect_other' / 'shared.py').write_text(
||||||| a4a8a6a8c
=======
    (
        tmp_path / 'packages' / 'di-effect-other' / 'src' / 'di_effect_other' / 'shared.py'
    ).parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    (
        tmp_path / 'packages' / 'di-effect-other' / 'src' / 'di_effect_other' / 'shared.py'
    ).write_text(
>>>>>>> dev
        'VALUE = 1\n',
        encoding='utf-8',
    )
    policy_path = tmp_path / 'module_dependency_contracts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                '',
                '[contracts]',
                'module_asset_kind = "Module"',
                'assembly_asset_kind = "Assembly"',
                '',
                '[[module_scope]]',
                'module_scope_id = "mod:di-effect-demo.core"',
                'module_scope = "di-effect-demo.core"',
                'assembly_id = "pkg:di-effect-demo"',
                'assembly = "di-effect-demo"',
                'owned_paths = ["packages/di-effect-demo/src/di_effect_demo/core/"]',
                'allowed_dependency_ids = ["mod:di-effect-other.shared"]',
                '',
                '[[module_scope]]',
                'module_scope_id = "mod:di-effect-other.shared"',
                'module_scope = "di-effect-other.shared"',
                'assembly_id = "pkg:di-effect-other"',
                'assembly = "di-effect-other"',
                'owned_paths = ["packages/di-effect-other/src/di_effect_other/shared.py"]',
                'allowed_dependency_ids = []',
            ]
        )
        + '\n',
    )

    original_repo_root = root_module.repo_root
    monkeypatch.setenv('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    monkeypatch.setattr(root_module, 'repo_root', lambda: tmp_path)
    try:
        with pytest.raises(
            ValueError,
            match="module scope 'di-effect-demo.core' must not target a different assembly",
        ):
            importlib.reload(module)
    finally:
        monkeypatch.delenv('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH', raising=False)
        monkeypatch.setattr(root_module, 'repo_root', original_repo_root)
        importlib.reload(module)
