"""Tests for repository runtime surface-path projections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.surface_registry.catalog as registry
import di_effect_tooling.repo.runtime.surface_registry.module_paths as module_paths
import di_effect_tooling.repo.runtime.surface_registry.policy_surfaces as governance_surfaces
import di_effect_tooling.repo.runtime.surface_registry.projection as module

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return repository root by walking to the bootstrap marker."""
    path = Path(__file__).resolve()
    for parent in path.parents:
        if (parent / 'repo_path_bootstrap.py').is_file():
            return parent
    message = f'Unable to locate repo root from {path}'
    raise RuntimeError(message)


# ============================================================================
# Tests
# ============================================================================


def test_command_plane_source_paths_track_registered_canonical_sources() -> None:
    assert registry.COMMAND_PLANE_SOURCE_PATHS_BY_SURFACE_ID['workspace.ide.apply'] == (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py'
    )
    assert registry.COMMAND_PLANE_SOURCE_PATHS_BY_SURFACE_ID['repo.temporal.runtime'] == (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py'
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py'
        in registry.COMMAND_PLANE_SOURCE_PATHS
    )


def test_tracked_canonical_surface_source_paths_include_wrapperless_package_entrypoints() -> None:
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py'
        in registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/diff.py'
        in registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/format_migration.py'
        in registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
    )
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/interface/framework.py'
        in registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
    )


def test_tracked_package_cli_surface_modules_are_canonical_sources_only() -> None:
    assert (
        registry.TRACKED_PACKAGE_CLI_SURFACE_MODULES == registry.TRACKED_CANONICAL_SURFACE_MODULES
    )


def test_repo_policy_check_cli_surfaces_are_inventoried_as_canonical_sources() -> None:
    root = _repo_root()
    cli_root = root / 'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli'
    missing = sorted(
        path.relative_to(root).as_posix()
        for path in cli_root.rglob('*.py')
        if path.name != '__init__.py'
        and path.relative_to(root).as_posix() not in registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
    )

    assert missing == []


def test_governance_registry_policy_check_cli_surfaces_drive_tracked_cli_modules() -> None:
    expected = {
        module_paths.surface_source_module_token(path)
        for path in governance_surfaces.policy_check_surface_paths()
        if path.startswith(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
        )
    }

    assert '' not in expected
    assert expected <= registry.TRACKED_PACKAGE_CLI_SURFACE_MODULES


def test_wrapperless_entrypoint_authorities_remain_canonical_sources() -> None:
    wrapperless_entrypoint_authorities = {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/control.py',
    }

    assert wrapperless_entrypoint_authorities <= registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS


def test_canonical_surface_source_path_does_not_project_deleted_wrappers() -> None:
    assert (
        module.canonical_surface_source_path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/env/install_requirements.py'
        )
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/env/install_requirements.py'
    )
    assert (
        module.canonical_surface_source_path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/env/manage_host_env.py'
        )
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/env/manage_host_env.py'
    )
    assert (
        module.canonical_surface_source_path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/runtime/single_agent.py'
        )
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/runtime/single_agent.py'
    )
    assert (
        module.canonical_surface_source_path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/workspace/ide/apply.py'
        )
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/workspace/ide/apply.py'
    )
    assert module.canonical_surface_source_path(
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py'
    ) == ('packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py')


def test_canonical_surface_module_source_path_projects_one_module_to_authority() -> None:
    assert (
        module.canonical_surface_module_source_path('di_effect_tooling.repo.requirements.control')
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/control.py'
    )
    assert (
        module.canonical_surface_module_source_path('di_effect_tooling.repo.host_env.control')
        == 'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py'
    )
    assert (
        module.canonical_surface_module_source_path('di_effect_tooling.python.cli.mypy')
        == 'packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py'
    )
    assert module.canonical_surface_module_source_path('unknown.module') == ''


def test_layout_cli_surfaces_stay_canonical_paths() -> None:
    layout_surface = 'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/filesystem/repo_root.py'

    assert module.canonical_surface_source_path(layout_surface) == layout_surface
