"""Command-plane coverage for sync entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.mcp.runtime.configuration.projections.examples as mcp_examples
import di_effect_tooling.mcp.runtime.configuration.projections.local_clients as mcp_local_config
import di_effect_tooling.mcp.runtime.configuration.projections.pkgdata as mcp_pkgdata
import di_effect_tooling.repo.docs.governance.sync.design_doc_counts as design_doc_counts
import di_effect_tooling.repo.docs.governance.sync.format_selection_guide as format_selection_guide
import di_effect_tooling.repo.package.metadata.build.sync_targets as sync_targets
import di_effect_tooling.repo.package.metadata.consistency.sync_metadata as sync_metadata
import di_effect_tooling.repo.package.metadata.consistency.sync_policy as sync_policy
import di_effect_tooling.repo.tool_stack.sync.lists as tool_stack_lists
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)

# ============================================================================
# Test Data
# ============================================================================

SYNC_ENTRYPOINTS = (
    (
        design_doc_counts,
        'di_effect_tooling.repo.docs.governance.sync.design_doc_counts',
    ),
    (
        format_selection_guide,
        'di_effect_tooling.repo.docs.governance.sync.format_selection_guide',
    ),
    (
        mcp_examples,
        'di_effect_tooling.mcp.runtime.configuration.projections.examples',
    ),
    (
        mcp_local_config,
        'di_effect_tooling.mcp.runtime.configuration.projections.local_clients',
    ),
    (
        mcp_pkgdata,
        'di_effect_tooling.mcp.runtime.configuration.projections.pkgdata',
    ),
    (
        sync_targets,
        'di_effect_tooling.repo.package.metadata.build.sync_targets',
    ),
    (
        sync_metadata,
        'di_effect_tooling.repo.package.metadata.consistency.sync_metadata',
    ),
    (
        sync_policy,
        'di_effect_tooling.repo.package.metadata.consistency.sync_policy',
    ),
    (
        tool_stack_lists,
        'di_effect_tooling.repo.tool_stack.sync.lists',
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'module_name'), SYNC_ENTRYPOINTS)
def test_sync_modules_are_command_plane_bound(module: object, module_name: str) -> None:
    bound_modules = {
        bound_module
        for spec in iter_command_plane_command_specs()
        for bound_module in spec.bound_modules
    }

    assert module.__file__ is not None
    assert callable(getattr(module, 'main', None)) or getattr(module, 'app', None) is not None
    assert module_name in bound_modules
