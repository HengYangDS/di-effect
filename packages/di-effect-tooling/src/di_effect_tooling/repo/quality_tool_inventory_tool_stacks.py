"""Quality inventory tool-stack collector.

Responsibility: Summarize canonical tool-stack posture for inventory/report generation.
Usage: Call collect_tool_stack_inventory from CLI/report orchestration.
Boundary: Pure registry serialization only; no launcher execution or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import cast

from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_tool_stack_inventory',
]

# ============================================================================
# Types and Constants
# ============================================================================

RuntimeSurfaceResolver = Callable[[Any], Any]

# ============================================================================
# Public API
# ============================================================================


def collect_tool_stack_inventory(
    *,
    tool_stack_registry: Optional[Iterable[Any]] = None,
    launcher_kinds: Iterable[str] = TOOL_STACK_LAUNCHER_KINDS,
    runtime_surface_fn: RuntimeSurfaceResolver = tool_stack_runtime_surface,
) -> Dict[str, object]:
    """Collect canonical tool-stack posture inventory.

    Args:
        tool_stack_registry (Optional[Iterable[Any]]): Canonical stack registry entries to summarize.
        launcher_kinds (Iterable[str]): Ordered launcher kinds used for summary counts.
        runtime_surface_fn (RuntimeSurfaceResolver):
            Adapter that maps registry entries to runtime launcher surfaces.

    Returns:
        Dict[str, object]: Summary payload for tiers, proof lanes, launchers, and stacks.
    """
    registry = (
        cast(Iterable[Any], TOOL_STACK_REGISTRY)
        if tool_stack_registry is None
        else tool_stack_registry
    )
    tier_counts = _empty_tier_counts()
    proof_lane_counts = _empty_proof_lane_counts()
    areas = set()
    default_enabled_stacks = []
    launcher_counts = dict.fromkeys(launcher_kinds, 0)
    launchable_count = 0
    compose_launcher_count = 0
    delegated_launcher_count = 0
    multi_variant_count = 0
    profiled_launcher_count = 0
    curated_action_count = 0
    entries: List[Dict[str, object]] = []
    for item in registry:
        surface = runtime_surface_fn(item)
        areas.add(item.area)
        tier_counts[item.tier] = int(tier_counts.get(item.tier, 0)) + 1
        proof_lane_counts[item.proof_lane] = int(proof_lane_counts.get(item.proof_lane, 0)) + 1
        launcher_counts[surface.launcher] = int(launcher_counts.get(surface.launcher, 0)) + 1
        if item.default_enabled:
            default_enabled_stacks.append(item.name)
        if surface.unified_launcher:
            launchable_count += 1
        if surface.launcher == 'compose':
            compose_launcher_count += 1
        if surface.delegated_launcher:
            delegated_launcher_count += 1
        if surface.multi_variant:
            multi_variant_count += 1
        if surface.launcher_profiles:
            profiled_launcher_count += 1
        if any(not profile.passthrough_actions for profile in surface.launcher_profiles):
            curated_action_count += 1
        entries.append(_serialize_tool_stack(item, surface))
    entries.sort(key=lambda row: (str(row['area']), str(row['name'])))
    default_enabled_stacks.sort()
    stack_count = len(entries)
    launcher_coverage_pct = (
        0.0 if stack_count == 0 else round((launchable_count / stack_count) * 100.0, 2)
    )
    return {
        'stack_count': stack_count,
        'area_count': len(areas),
        'default_enabled_count': len(default_enabled_stacks),
        'default_enabled_stacks': default_enabled_stacks,
        'launchable_count': launchable_count,
        'launcher_coverage_pct': launcher_coverage_pct,
        'compose_launcher_count': compose_launcher_count,
        'delegated_launcher_count': delegated_launcher_count,
        'multi_variant_count': multi_variant_count,
        'profiled_launcher_count': profiled_launcher_count,
        'curated_action_count': curated_action_count,
        'launcher_counts': launcher_counts,
        'tier_counts': tier_counts,
        'proof_lane_counts': proof_lane_counts,
        'stacks': entries,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_tier_counts() -> Dict[str, int]:
    """Return empty tier counters.

    Returns:
        Dict[str, int]: Tier counter mapping initialized to zero.
    """
    return {
        'primary': 0,
        'extended': 0,
        'exploratory': 0,
    }


def _empty_proof_lane_counts() -> Dict[str, int]:
    """Return empty proof-lane counters.

    Returns:
        Dict[str, int]: Proof-lane counter mapping initialized to zero.
    """
    return {
        'default': 0,
        'scheduled': 0,
        'manual': 0,
    }


def _serialize_launcher_profile(profile: Any) -> Dict[str, object]:
    """Serialize one launcher profile to JSON-like data.

    Args:
        profile (Any): Launcher profile object exposed by the runtime surface.

    Returns:
        Dict[str, object]: JSON-like launcher profile payload.
    """
    return {
        'variant': profile.variant,
        'target': profile.target,
        'actions': list(profile.actions),
        'action_aliases': [
            '{0}={1}'.format(alias, action) for alias, action in profile.action_aliases
        ],
        'default_args': list(profile.default_args),
        'example_actions': list(profile.example_actions),
        'passthrough_actions': bool(profile.passthrough_actions),
        'forward_action': bool(profile.forward_action),
    }


def _serialize_tool_stack(item: Any, surface: Any) -> Dict[str, object]:
    """Serialize one tool-stack entry to JSON-like data.

    Args:
        item (Any): Tool-stack registry entry.
        surface (Any): Runtime launcher surface for the entry.

    Returns:
        Dict[str, object]: JSON-like tool-stack payload.
    """
    return {
        'name': item.name,
        'area': item.area,
        'tier': item.tier,
        'proof_lane': item.proof_lane,
        'default_enabled': bool(item.default_enabled),
        'launcher': surface.launcher,
        'launcher_targets': list(surface.launcher_targets),
        'unified_launcher': bool(surface.unified_launcher),
        'variant_names': list(surface.variant_names),
        'readme': item.readme,
        'compose': list(item.compose),
        'launcher_profile_count': len(surface.launcher_profiles),
        'launcher_profiles': [
            _serialize_launcher_profile(profile) for profile in surface.launcher_profiles
        ],
    }
