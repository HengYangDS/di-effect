"""Tests for module dependency contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
import importlib
from pathlib import Path
from typing import Tuple

import pytest

import di_effect_tooling.repo.module.dependency_policy as module
import di_effect_tooling.repo.runtime.paths.root as root_module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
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


def _sorted_ids(*module_scope_ids: str) -> Tuple[str, ...]:
    return tuple(sorted(module_scope_ids))


# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    workflow_owned_paths = module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
        'mod:di-effect-tooling.workflow'
    ]
    execution_owned_paths = module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
        'mod:di-effect-tooling.workflow.execution'
    ]
    assert module.MODULE_DEPENDENCY_CONTRACTS_MODULE_ASSET_KIND == 'Module'
    assert module.MODULE_DEPENDENCY_CONTRACTS_ASSEMBLY_ASSET_KIND == 'Assembly'
    assert (
        'mod:di-effect-tooling.repo.module'
        in module.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY['di-effect-tooling']
    )
    assert (
        'mod:di-effect-tooling.repo.opportunity'
        in module.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY['di-effect-tooling']
    )
    assert (
        'mod:di-effect-tooling.mcp.runtime'
        in module.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY['di-effect-tooling']
    )
    assert (
        'mod:di-effect-tooling.mcp.runtime.configuration.projections'
        in module.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY['di-effect-tooling']
    )
    assert (
        'mod:di-effect-tooling.repo.transition_packs.projection'
        in module.MODULE_DEPENDENCY_SCOPE_IDS_BY_ASSEMBLY['di-effect-tooling']
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.mcp.runtime'
    ] == _sorted_ids(
        'mod:di-effect-tooling.config',
        'mod:di-effect-tooling.mcp.runtime.host',
        'mod:di-effect-tooling.package_resources',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.infrastructure',
        'mod:di-effect-tooling.work_tracking',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.mcp.runtime.configuration.projections'
    ] == _sorted_ids(
        'mod:di-effect-tooling.cli',
        'mod:di-effect-tooling.git',
        'mod:di-effect-tooling.mcp.runtime',
        'mod:di-effect-tooling.mcp.runtime.host',
        'mod:di-effect-tooling.repo.infrastructure',
        'mod:di-effect-tooling.repo.work_tracking',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.mcp.servers'
    ] == _sorted_ids(
        'mod:di-effect-tooling.cli',
        'mod:di-effect-tooling.git',
        'mod:di-effect-tooling.mcp.runtime',
        'mod:di-effect-tooling.mcp.runtime.configuration.projections',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.artifact_defaults',
        'mod:di-effect-tooling.repo.control_plane',
        'mod:di-effect-tooling.repo.docs',
        'mod:di-effect-tooling.repo.policy',
        'mod:di-effect-tooling.repo.infrastructure',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.opportunity'
    ] == _sorted_ids(
        'mod:di-effect-tooling.cli',
        'mod:di-effect-tooling.kernel',
        'mod:di-effect-tooling.mcp.runtime',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.artifact_defaults',
        'mod:di-effect-tooling.repo.ci',
        'mod:di-effect-tooling.repo.config',
        'mod:di-effect-tooling.repo.infrastructure',
        'mod:di-effect-tooling.work_tracking',
        'mod:di-effect-tooling.workflow',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.docs'
    ] == _sorted_ids(
        'mod:di-effect-tooling.cli',
        'mod:di-effect-tooling.docs',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.artifact_defaults',
        'mod:di-effect-tooling.repo.policy',
        'mod:di-effect-tooling.repo.infrastructure',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.task_branch'
    ] == _sorted_ids(
        'mod:di-effect-tooling.git',
        'mod:di-effect-tooling.process',
        'mod:di-effect-tooling.repo.naming',
        'mod:di-effect-tooling.repo.infrastructure',
        'mod:di-effect-tooling.repo.task_worktree',
    )
    assert module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.transition_packs.projection'
    ] == _sorted_ids('mod:di-effect-tooling.repo.infrastructure')
    assert (
        'mod:di-effect-tooling.repo.transition_packs.projection'
        in module.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.autonomy'
        ]
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/module/'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID['mod:di-effect-tooling.repo.module']
    )
    opportunity_owned_paths = module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.opportunity'
    ]
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/'
        in opportunity_owned_paths
    )
    assert (
        'mod:di-effect-tooling.repo.opportunity.cli'
        not in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/__init__.py'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.infrastructure'
        ]
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/paths/'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.infrastructure'
        ]
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/env/'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.infrastructure'
        ]
    )
    transition_projection_owned_paths = module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
        'mod:di-effect-tooling.repo.transition_packs.projection'
    ]
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/catalog.py'
        in transition_projection_owned_paths
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/'
        in transition_projection_owned_paths
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/coercion.py'
        in workflow_owned_paths
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/coercion.py'
        not in execution_owned_paths
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/support/steps.py'
        in execution_owned_paths
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/support/policy_runtime.py'
        in execution_owned_paths
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/support/policy_runtime.py'
        not in workflow_owned_paths
    )
    assert module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID['mod:di-effect-tooling.repo.docs'] == (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/docs/',
    )
    assert module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
        'mod:di-effect-tooling.mcp.runtime.configuration.projections'
    ] == (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/projections/',
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/runbook_registry.py'
        not in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID['mod:di-effect-tooling.repo.policy']
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/identity.py'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.task_branch'
        ]
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/support/'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.task_branch'
        ]
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/branches/'
        in module.MODULE_DEPENDENCY_OWNED_PATHS_BY_SCOPE_ID[
            'mod:di-effect-tooling.repo.task_worktree'
        ]
    )


def test_default_owned_paths_exist_on_disk() -> None:
    root = root_module.repo_root()
    state = module.load_module_dependency_contracts(root)

    missing = [
        owned_path
        for row in state.scope_rows
        for owned_path in row.owned_paths
        if not (root / owned_path.rstrip('/')).exists()
    ]

    assert missing == []


def test_mcp_runtime_sources_do_not_import_server_modules() -> None:
    root = root_module.repo_root()
    runtime_root = (
        root / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'mcp' / 'runtime'
    )
    offenders = []

    for source_path in sorted(runtime_root.rglob('*.py')):
        tree = ast.parse(source_path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            module_name = ''
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = str(alias.name)
                    if name == 'di_effect_tooling.mcp.servers' or name.startswith(
                        'di_effect_tooling.mcp.servers.'
                    ):
                        offenders.append(source_path.relative_to(root).as_posix())
            elif isinstance(node, ast.ImportFrom):
                module_name = str(node.module or '')
                if module_name == 'di_effect_tooling.mcp.servers' or module_name.startswith(
                    'di_effect_tooling.mcp.servers.'
                ):
                    offenders.append(source_path.relative_to(root).as_posix())

    assert offenders == []


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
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


def test_policy_rejects_cross_assembly_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / 'packages' / 'di-effect-demo' / 'src' / 'di_effect_demo' / 'core').mkdir(
        parents=True,
        exist_ok=True,
    )
    (
        tmp_path / 'packages' / 'di-effect-other' / 'src' / 'di_effect_other' / 'shared.py'
    ).parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    (
        tmp_path / 'packages' / 'di-effect-other' / 'src' / 'di_effect_other' / 'shared.py'
    ).write_text(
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
            reloaded = importlib.reload(module)
            _ = reloaded.MODULE_DEPENDENCY_SCOPE_ROWS
    finally:
        monkeypatch.delenv('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH', raising=False)
        monkeypatch.setattr(root_module, 'repo_root', original_repo_root)
        importlib.reload(module)


def test_reload_defers_invalid_owned_paths_until_contract_access(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'module_dependency_contracts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-21"',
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
                'owned_paths = ["packages/di-effect-demo/src/di_effect_demo/core.py"]',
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
            match=r'module_scope\.owned_paths references missing path',
        ):
            reloaded = importlib.reload(module)
            _ = reloaded.MODULE_DEPENDENCY_SCOPE_ROWS
    finally:
        monkeypatch.delenv('DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_PATH', raising=False)
        monkeypatch.setattr(root_module, 'repo_root', original_repo_root)
        importlib.reload(module)
