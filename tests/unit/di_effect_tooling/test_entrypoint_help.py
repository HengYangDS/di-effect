"""Registry-smoke tests for package-owned command modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)

# ============================================================================
# Test Data
# ============================================================================

MODULES = (
    'di_effect_tooling.docs.cli.build',
    'di_effect_tooling.docs.checks.cli.run',
    'di_effect_tooling.docs.mermaid.layout_compare',
    'di_effect_tooling.docs.mermaid.render',
    'di_effect_tooling.docs.quality.markdown.formatting',
    'di_effect_tooling.docs.quality.prose.vale',
    'di_effect_tooling.docs.docos.rollout.control',
    'di_effect_tooling.docs.automation.optimize.agentic.ci_gate',
    'di_effect_tooling.docs.automation.optimize.agentic.pipeline',
    'di_effect_tooling.docs.automation.optimize.agentic.workflow.control',
    'di_effect_tooling.python.cli.docformatter',
    'di_effect_tooling.python.cli.docstr_coverage',
    'di_effect_tooling.python.cli.pydoclint',
    'di_effect_tooling.python.cli.mypy.control',
    'di_effect_tooling.python.cli.ty',
    'di_effect_tooling.lint.cli.deptry',
    'di_effect_tooling.format.cli.taplo_local',
    'di_effect_tooling.lint.cli.gitleaks_local',
    'di_effect_tooling.lint.cli.pip_audit',
    'di_effect_tooling.openspec.cli.container_mcp_smoke',
    'di_effect_tooling.openspec.cli.toolchain_probe',
    'di_effect_tooling.openspec.cli.full_chain_drill',
    'di_effect_tooling.repo.docs.governance.archive_candidate_queue',
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module_name', MODULES)
def test_package_command_modules_import_and_expose_callables(module_name: str) -> None:
    module = importlib.import_module(module_name)

    assert callable(getattr(module, 'main', None)) or getattr(module, 'app', None) is not None


@pytest.mark.parametrize('module_name', MODULES)
def test_package_command_modules_are_bound_to_command_plane(module_name: str) -> None:
    bound_modules = {
        bound_module
        for spec in iter_command_plane_command_specs()
        for bound_module in spec.bound_modules
    }

    assert module_name in bound_modules
