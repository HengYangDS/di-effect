"""Compatibility wrappers for shared quality tooling inventory analysis helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_tooling.repo.governance_kernel import load_governance_kernel_profile
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface
from scripts._shared.quality_tool_inventory_analysis import collect_lint_config_inventory
from scripts._shared.quality_tool_inventory_analysis import collect_script_inventory
from scripts._shared.quality_tool_inventory_analysis import collect_tool_stack_inventory

# ============================================================================
# Helpers
# ============================================================================


def _collect_lint_config_inventory_surface(root: Path) -> Dict[str, object]:
    """Collect lint configuration inventory through the compatibility surface."""
    return collect_lint_config_inventory(root)


def _collect_script_inventory_surface(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    *,
    load_governance_kernel_profile_fn=load_governance_kernel_profile,
) -> Dict[str, object]:
    """Collect script coverage inventory through the compatibility surface."""
    return collect_script_inventory(
        root,
        policy_inventory,
        pre_commit_inventory,
        justfile_inventory,
        load_governance_kernel_profile_fn=load_governance_kernel_profile_fn,
    )


def _collect_tool_stack_inventory_surface(
    *,
    tool_stack_registry=TOOL_STACK_REGISTRY,
    launcher_kinds=TOOL_STACK_LAUNCHER_KINDS,
    runtime_surface_fn=tool_stack_runtime_surface,
) -> Dict[str, object]:
    """Collect tool stack inventory through the compatibility surface."""
    return collect_tool_stack_inventory(
        tool_stack_registry=tool_stack_registry,
        launcher_kinds=launcher_kinds,
        runtime_surface_fn=runtime_surface_fn,
    )
