"""Tests for surface-registry module/path conversion helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.runtime.surface_registry.module_paths as module

# ============================================================================
# Tests
# ============================================================================


def test_surface_module_source_path_resolves_package_policy_check_cli_module() -> None:
    assert module.surface_module_source_path(
        'di_effect_tooling.repo.policy.checks.cli.governance.scope.guidance'
    ) == (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
        'governance/scope/guidance.py'
    )


def test_surface_module_source_path_resolves_explicit_package_main_module() -> None:
    assert module.surface_module_source_path('di_effect_tooling.mcp') == (
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py'
    )


def test_surface_module_source_path_resolves_packaged_mypy_module() -> None:
    assert module.surface_module_source_path('di_effect_tooling.python.cli.mypy') == (
        'packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py'
    )


def test_surface_source_module_token_resolves_package_policy_check_cli_path() -> None:
    assert (
        module.surface_source_module_token(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
            'governance/access/facts.py'
        )
        == 'di_effect_tooling.repo.policy.checks.cli.governance.access.facts'
    )


def test_surface_source_module_token_resolves_explicit_package_main_path() -> None:
    assert (
        module.surface_source_module_token(
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py'
        )
        == 'di_effect_tooling.mcp'
    )


def test_surface_source_module_token_resolves_packaged_mypy_path() -> None:
    assert (
        module.surface_source_module_token(
            'packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py'
        )
        == 'di_effect_tooling.python.cli.mypy'
    )


def test_surface_source_module_token_resolves_script_path() -> None:
    assert module.surface_source_module_token(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py'
    ) == ('di_effect_tooling.repo.section_governance.cli.sections')


def test_surface_source_module_token_returns_empty_for_unknown_path() -> None:
    assert module.surface_source_module_token('docs/guide.md') == ''
