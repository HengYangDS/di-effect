"""Tests for shared CLI runtime-binding helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.artifacts.control as docs_artifacts_control_module
import di_effect_tooling.repo.host_env.__main__ as host_env_main_module
import di_effect_tooling.repo.package.cli.boundaries.init as package_init_module
import di_effect_tooling.repo.policy.checks.cli.imports.portability as portability_imports_module
import di_effect_tooling.repo.policy.checks.cli.interface.framework as framework_module
import di_effect_tooling.repo.quality_tool_inventory.cli.generate as quality_inventory_generate_module
import di_effect_tooling.repo.requirements.__main__ as requirements_main_module
import di_effect_tooling.repo.task_branch.cli.export_submit_branch as export_submit_branch_module
import di_effect_tooling.repo.workspace.cli.setup_git as setup_git_module
import di_effect_tooling.tests.cli.run as run_tests_main
import di_effect_tooling.work_tracking.runtime.cli.provider as work_tracking_provider_module
from di_effect_tooling.cli.runtime_support.binding import option_from_defaults
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from di_effect_tooling.cli.runtime_support.binding import toggle_from_defaults
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_option_from_defaults_uses_namespace_default_and_flag() -> None:
    option = option_from_defaults(
        TestNamespace(profile='weekly'),
        'profile',
        'Autonomy profile help.',
        min=1,
    )

    assert option.default == 'weekly'
    assert option.help == 'Autonomy profile help.'
    assert option.param_decls == ('--profile',)
    assert option.min == 1


def test_toggle_from_defaults_uses_namespace_default_and_toggle_flag() -> None:
    option = toggle_from_defaults(
        TestNamespace(commit=True),
        'commit',
        '--commit/--no-commit',
        'Commit control help.',
    )

    assert option.default is True
    assert option.help == 'Commit control help.'
    assert option.param_decls == ('--commit/--no-commit',)


def test_resolve_runtime_path_uses_repo_cli_module_file_without_git_wrapper_projection() -> None:
    assert (
        resolve_runtime_path(
            path=None,
            namespace=export_submit_branch_module.__dict__,
            role='script_path',
        )
        == Path(export_submit_branch_module.__file__).resolve()
    )


def test_resolve_runtime_path_uses_workspace_cli_module_file_without_git_wrapper_projection() -> (
    None
):
    assert (
        resolve_runtime_path(
            path=None,
            namespace=setup_git_module.__dict__,
            role='script_path',
        )
        == Path(setup_git_module.__file__).resolve()
    )


def test_resolve_runtime_path_uses_policy_cli_module_file_without_wrapper_projection() -> None:
    assert (
        resolve_runtime_path(
            path=None,
            namespace=framework_module.__dict__,
            role='script_path',
        )
        == Path(framework_module.__file__).resolve()
    )


def test_resolve_runtime_path_uses_imports_cli_module_file_without_wrapper_projection() -> None:
    assert (
        resolve_runtime_path(
            path=None,
            namespace=portability_imports_module.__dict__,
            role='script_path',
        )
        == Path(portability_imports_module.__file__).resolve()
    )


def test_resolve_runtime_path_uses_package_boundary_cli_module_file_without_wrapper_projection() -> (
    None
):
    assert (
        resolve_runtime_path(
            path=None,
            namespace=package_init_module.__dict__,
            role='script_path',
        )
        == Path(package_init_module.__file__).resolve()
    )


def test_resolve_runtime_path_projects_scripts_env_wrapper_from_repo_cli_module() -> None:
    assert (
        resolve_runtime_path(
            path=None,
            namespace=host_env_main_module.__dict__,
            role='script_path',
        )
        == Path(host_env_main_module.__file__).resolve()
    )


def test_resolve_runtime_path_projects_scripts_install_wrapper_from_repo_cli_module() -> None:
    assert (
        resolve_runtime_path(
            path=None,
            namespace=requirements_main_module.__dict__,
            role='script_path',
        )
        == Path(requirements_main_module.__file__).resolve()
    )


def test_resolve_runtime_path_falls_back_to_docs_artifact_module_file() -> None:
    assert (
        resolve_runtime_path(
            path=None,
            namespace=docs_artifacts_control_module.__dict__,
            role='script_path',
        )
        == Path(docs_artifacts_control_module.__file__).resolve()
    )


def test_resolve_runtime_path_uses_quality_inventory_cli_module_file_without_wrapper_projection() -> (
    None
):
    assert (
        resolve_runtime_path(
            path=None,
            namespace=quality_inventory_generate_module.__dict__,
            role='script_path',
        )
        == Path(quality_inventory_generate_module.__file__).resolve()
    )


def test_resolve_runtime_path_uses_canonical_run_entrypoint_module_file() -> None:
    assert resolve_runtime_path(
        path=None,
        namespace=run_tests_main.__dict__,
        role='script_path',
    ) == Path(run_tests_main.__file__)


def test_resolve_runtime_path_falls_back_to_namespace_file_for_unprojected_docs_module() -> None:
    assert resolve_runtime_path(
        path=None,
        namespace={
            '__name__': 'di_effect_tooling.docs.docos.registry.cli.create',
            '__file__': __file__,
        },
        role='script_path',
    ) == Path(__file__)


def test_resolve_runtime_path_uses_work_tracking_cli_module_file_without_wrapper_projection() -> (
    None
):
    assert (
        resolve_runtime_path(
            path=None,
            namespace=work_tracking_provider_module.__dict__,
            role='script_path',
        )
        == Path(work_tracking_provider_module.__file__).resolve()
    )


def test_resolve_runtime_path_falls_back_to_namespace_file_for_non_projected_modules() -> None:
    assert resolve_runtime_path(
        path=None,
        namespace=globals(),
        role='script_path',
    ) == Path(__file__)
