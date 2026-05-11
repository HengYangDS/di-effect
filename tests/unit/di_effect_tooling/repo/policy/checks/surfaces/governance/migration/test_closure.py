"""Tests for governed surface-migration closure helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.migration.closure as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _configure_surface_authority(
    monkeypatch: pytest.MonkeyPatch,
    *,
    tracked_paths: object = (),
    canonical_paths: object = (),
    registry_check_paths: object = (),
    registry_module_paths: object = (),
) -> None:
    monkeypatch.setattr(module, '_tracked_repo_paths', lambda root: frozenset(tracked_paths))
    monkeypatch.setattr(
        module.surface_path_registry,
        'TRACKED_CANONICAL_SURFACE_SOURCE_PATHS',
        frozenset(canonical_paths),
    )
    monkeypatch.setattr(module, 'policy_check_surface_paths', lambda: tuple(registry_check_paths))
    monkeypatch.setattr(module, 'policy_module_surface_paths', lambda: tuple(registry_module_paths))


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_git_tracking_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _raise(_root: Path) -> NoReturn:
        raise RuntimeError('git ls-files failed')

    monkeypatch.setattr(module, '_tracked_repo_paths', _raise)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == ['git ls-files failed']


def test_collect_issues_flags_untracked_canonical_surface_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rel_path = 'packages/demo.py'
    write_text_fixture(tmp_path / rel_path)
    _configure_surface_authority(monkeypatch, canonical_paths=(rel_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == ['canonical surface path is not tracked: packages/demo.py']


def test_collect_issues_flags_missing_canonical_surface_path_on_disk(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rel_path = 'packages/demo.py'
    _configure_surface_authority(
        monkeypatch, tracked_paths=(rel_path,), canonical_paths=(rel_path,)
    )

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == ['canonical surface path is missing on disk: packages/demo.py']


def test_collect_issues_flags_uninventoried_policy_check_cli_surface(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rel_path = module._POLICY_CHECK_CLI_ROOT / 'governance' / 'scope' / 'demo.py'
    write_text_fixture(tmp_path / rel_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'package-owned policy check CLI surface is not inventoried in surface_paths: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/scope/demo.py'
    ]


def test_collect_issues_flags_direct_policy_check_cli_root_module(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rel_path = module._POLICY_CHECK_CLI_ROOT / 'demo.py'
    write_text_fixture(tmp_path / rel_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'policy check CLI root must stay boundary-only; move direct module into a semantic '
        'subpackage: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/demo.py',
        'package-owned policy check CLI surface is not inventoried in surface_paths: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/demo.py',
    ]


def test_collect_issues_flags_direct_governance_policy_check_cli_root_module(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rel_path = module._POLICY_CHECK_CLI_ROOT / 'governance' / 'demo.py'
    write_text_fixture(tmp_path / rel_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'governance policy check CLI root must stay boundary-only; move direct module into a '
        'semantic subpackage: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/demo.py',
        'package-owned policy check CLI surface is not inventoried in surface_paths: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/demo.py',
    ]


def test_collect_issues_flags_direct_governance_surface_root_module(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rel_path = module._GOVERNANCE_SURFACE_ROOT / 'demo.py'
    write_text_fixture(tmp_path / rel_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'governance surface root must stay boundary-only; move direct module into a semantic '
        'subpackage: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/demo.py'
    ]


def test_collect_issues_flags_registry_paths_that_are_not_tracked(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    check_path = 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
    module_path = 'packages/demo/policy.py'
    write_text_fixture(tmp_path / check_path)
    write_text_fixture(tmp_path / module_path)
    _configure_surface_authority(
        monkeypatch,
        registry_check_paths=(check_path,),
        registry_module_paths=(module_path,),
    )

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'governance surface registry check path is not tracked: packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py',
        'governance surface registry module path is not tracked: packages/demo/policy.py',
    ]


def test_collect_issues_flags_tracked_flat_surface_residue(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    flat_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'json_rendering.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(flat_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'tracked retired flat surface predecessor remains after nested surface migration: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'json_rendering.py'
    ]


def test_collect_issues_flags_retired_nested_surface_residue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'execution/boundary_policy.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired nested surface residue remains tracked after private-package convergence: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'execution/boundary_policy.py'
    ]


def test_collect_issues_flags_retired_alias_surface_residue_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/commands.py'
    )
    write_text_fixture(tmp_path / retired_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'removed alias-surface residue remains present: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/commands.py'
    ]


def test_collect_issues_flags_retired_alias_surface_residue_when_tracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/commands.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'removed alias-surface residue remains tracked: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/commands.py'
    ]


def test_collect_issues_flags_retired_policy_check_facade_file_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        module._POLICY_CHECK_CLI_ROOT / (module._RETIRED_ROOT_ISSUE_FACADE_STEM + '.py')
    ).as_posix()
    write_text_fixture(tmp_path / retired_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [f'removed policy-check facade residue remains present: {retired_path}']


def test_collect_issues_flags_retired_policy_check_facade_package_when_tracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        module._POLICY_CHECK_CLI_ROOT / module._RETIRED_ROOT_ISSUE_FACADE_STEM / 'checks.py'
    ).as_posix()
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [f'removed policy-check facade residue remains tracked: {retired_path}']


def test_collect_issues_flags_retired_policy_check_facade_empty_package_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        module._POLICY_CHECK_CLI_ROOT / module._RETIRED_ROOT_ISSUE_FACADE_STEM
    ).as_posix()
    (tmp_path / retired_path).mkdir(parents=True)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [f'removed policy-check facade residue remains present: {retired_path}']


def test_collect_issues_flags_retired_policy_check_facade_text_residue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/demo.py'
    token = 'run_root_' + 'issue_check'
    write_text_fixture(path, f'CALL = "{token}"\n')
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'removed policy-check facade text residue remains present: '
        f'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/demo.py contains {token}'
    ]


def test_collect_issues_flags_retired_mcp_normalize_profile_residue_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/'
        'normalize/profiles/names.py'
    )
    write_text_fixture(tmp_path / retired_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired MCP normalize profile residue remains present: '
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/'
        'normalize/profiles/names.py'
    ]


def test_collect_issues_flags_retired_mcp_normalize_profile_residue_when_tracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/'
        'normalize/profiles/requirements.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired MCP normalize profile residue remains tracked: '
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/'
        'normalize/profiles/requirements.py'
    ]


def test_collect_issues_flags_retired_mcp_schema_flat_module_residue_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/'
        'schema_normalization.py'
    )
    write_text_fixture(tmp_path / retired_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired MCP schema flat-module residue remains present: '
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/'
        'schema_normalization.py'
    ]


def test_collect_issues_flags_retired_mcp_schema_flat_module_residue_when_tracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/schema.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired MCP schema flat-module residue remains tracked: '
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/'
        'schema.py'
    ]


def test_collect_issues_flags_retired_split_model_monolith_residue_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'governance/authority/_tooling_core/policy/model.py'
    )
    write_text_fixture(tmp_path / retired_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired split model residue remains present: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'governance/authority/_tooling_core/policy/model.py'
    ]


def test_collect_issues_flags_retired_split_model_module_when_tracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'governance/authority/_tooling_core/policy/family.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired split model residue remains tracked: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/'
        'governance/authority/_tooling_core/policy/family.py'
    ]


def test_collect_issues_flags_retired_directory_split_residue_on_disk(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults/workspace/docs.py'
    )
    write_text_fixture(tmp_path / retired_path)
    _configure_surface_authority(monkeypatch)

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired artifact-defaults package residue remains present: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults/'
        'workspace/docs.py'
    ]


def test_collect_issues_flags_retired_directory_split_residue_when_tracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    retired_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults/__init__.py'
    )
    _configure_surface_authority(monkeypatch, tracked_paths=(retired_path,))

    issues = module.collect_surface_migration_closure_issues(tmp_path)

    assert issues == [
        'retired artifact-defaults package residue remains tracked: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults/__init__.py'
    ]


def test_collect_issues_returns_no_issues_when_surface_authority_is_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cli_path = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
        'governance/migration/closure.py'
    )
    check_path = 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
    policy_path = 'packages/demo/policy.py'
    write_text_fixture(tmp_path / cli_path, 'def main() -> int:\n    return 0\n')
    write_text_fixture(tmp_path / check_path)
    write_text_fixture(tmp_path / policy_path, 'POLICY = True\n')
    _configure_surface_authority(
        monkeypatch,
        tracked_paths=(cli_path, check_path, policy_path),
        canonical_paths=(cli_path,),
        registry_check_paths=(check_path,),
        registry_module_paths=(policy_path,),
    )

    assert module.collect_surface_migration_closure_issues(tmp_path) == []
