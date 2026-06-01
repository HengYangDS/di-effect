"""Tests for repository surface changed-scope target mapping."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.tests.changed.selection import _collect_precise_targets
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
COMMAND_PLANE_REGISTRY_CATALOG_TEST = (
    ROOT
    / 'tests'
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'runtime'
    / 'test_command_plane_registry_catalog.py'
)
COMMAND_PLANE_CYCLOPTS_PILOTS_TEST = (
    ROOT
    / 'tests'
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'runtime'
    / 'test_command_plane_cyclopts_pilots.py'
)
CLI_FRAMEWORK_POLICY_TEST = (
    ROOT / 'tests' / 'unit' / 'di_effect_tooling' / 'repo' / 'test_cli_framework_policy.py'
)
CLI_FRAMEWORK_INTERFACE_TEST = (
    ROOT
    / 'tests'
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'policy'
    / 'checks'
    / 'cli'
    / 'interface'
    / 'test_framework.py'
)

# ============================================================================
# Tests
# ============================================================================


def test_cli_framework_policy_change_selects_command_plane_closure_tests() -> None:
    selected = set(_collect_precise_targets(ROOT, '.config/tooling/repo/cli_framework.toml'))

    assert {
        COMMAND_PLANE_REGISTRY_CATALOG_TEST,
        COMMAND_PLANE_CYCLOPTS_PILOTS_TEST,
        CLI_FRAMEWORK_POLICY_TEST,
        CLI_FRAMEWORK_INTERFACE_TEST,
    }.issubset(selected)


def test_command_plane_registry_manifest_change_selects_catalog_contracts() -> None:
    selected = set(
        _collect_precise_targets(
            ROOT,
            (
                'packages/di-effect-cli/src/di_effect_cli/pkgdata/'
                'command_plane/registry/catalog.json'
            ),
        )
    )

    assert {COMMAND_PLANE_REGISTRY_CATALOG_TEST, COMMAND_PLANE_CYCLOPTS_PILOTS_TEST}.issubset(
        selected
    )


def test_command_plane_registry_extension_change_selects_catalog_contracts() -> None:
    selected = set(
        _collect_precise_targets(
            ROOT,
            (
                'packages/di-effect-cli/src/di_effect_cli/pkgdata/'
                'command_plane/registry/extensions/config_checks.json'
            ),
        )
    )

    assert {COMMAND_PLANE_REGISTRY_CATALOG_TEST, COMMAND_PLANE_CYCLOPTS_PILOTS_TEST}.issubset(
        selected
    )
