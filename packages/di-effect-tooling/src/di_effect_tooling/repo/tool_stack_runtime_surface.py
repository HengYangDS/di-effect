"""Canonical runtime surface helpers for tracked tool stacks.

Responsibility: Classify tool-stack launcher kinds and variant shapes from the registry.
Usage: Import in CLI, checks, and governance/reporting generators.
Boundary: Pure metadata derivation; no filesystem or process access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_POLICY_ALLOWED_LAUNCHERS
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackLauncherProfile
from di_effect_tooling.repo.tool_stack_registry_policy import ToolStackRegistryEntry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TOOL_STACK_LAUNCHER_KINDS',
    'ToolStackRuntimeSurface',
    'tool_stack_compose_variant_name',
    'tool_stack_runtime_surface',
]

# ============================================================================
# Types and Constants
# ============================================================================

TOOL_STACK_LAUNCHER_KINDS = TOOL_STACK_POLICY_ALLOWED_LAUNCHERS


@frozen
class ToolStackRuntimeSurface:
    """Resolved runtime surface for one tracked stack.

    Attributes:
        launcher (str): Canonical launcher kind for the stack.
        launcher_targets (Tuple[str, ...]): Concrete launcher targets or commands.
        launcher_profiles (Tuple[ToolStackLauncherProfile, ...]): Launcher profiles from registry data.
        unified_launcher (bool): Whether one launcher entry covers the full stack.
        delegated_launcher (bool): Whether launching is delegated through profiles.
        compose_backed (bool): Whether the stack is backed by Docker Compose assets.
        multi_variant (bool): Whether the stack exposes multiple runtime variants.
        variant_names (Tuple[str, ...]): Stable variant names derived from registry data.
    """

    launcher: str
    launcher_targets: Tuple[str, ...]
    launcher_profiles: Tuple[ToolStackLauncherProfile, ...]
    unified_launcher: bool
    delegated_launcher: bool
    compose_backed: bool
    multi_variant: bool
    variant_names: Tuple[str, ...]


# ============================================================================
# Public API
# ============================================================================


def tool_stack_compose_variant_name(compose_rel: str, stack_name: str) -> str:
    """Return a stable variant name for one compose file.

    Args:
        compose_rel (str): Relative compose file path.
        stack_name (str): Stack name used as a fallback token.

    Returns:
        str: Stable variant name derived from the compose file path.
    """
    filename = str(compose_rel).replace('\\', '/').rsplit('/', 1)[-1]
    if filename.startswith('docker-compose.'):
        filename = filename[len('docker-compose.') :]
    if filename.endswith('.yaml'):
        filename = filename[: -len('.yaml')]
    elif filename.endswith('.yml'):
        filename = filename[: -len('.yml')]
    token = filename.strip()
    return token or str(stack_name).strip().replace('_', '-')


def tool_stack_runtime_surface(entry: ToolStackRegistryEntry) -> ToolStackRuntimeSurface:
    """Return the canonical runtime surface for one registry entry.

    Args:
        entry (ToolStackRegistryEntry): Registry entry describing one tracked stack.

    Returns:
        ToolStackRuntimeSurface: Canonical runtime surface derived from the registry entry.
    """
    profile_variant_names = tuple(
        profile.variant for profile in entry.launcher_profiles if str(profile.variant).strip()
    )
    compose_variant_names = tuple(
        tool_stack_compose_variant_name(compose_rel, entry.name) for compose_rel in entry.compose
    )
    variant_names = profile_variant_names or compose_variant_names
    if entry.launcher == 'compose':
        return ToolStackRuntimeSurface(
            launcher=entry.launcher,
            launcher_targets=('docker compose',),
            launcher_profiles=(),
            unified_launcher=True,
            delegated_launcher=False,
            compose_backed=True,
            multi_variant=len(variant_names) > 1,
            variant_names=variant_names,
        )
    if entry.launcher == 'readme-only':
        return ToolStackRuntimeSurface(
            launcher=entry.launcher,
            launcher_targets=((entry.readme,) if entry.readme else ()),
            launcher_profiles=(),
            unified_launcher=False,
            delegated_launcher=False,
            compose_backed=False,
            multi_variant=False,
            variant_names=(),
        )
    return ToolStackRuntimeSurface(
        launcher=entry.launcher,
        launcher_targets=tuple(profile.target for profile in entry.launcher_profiles),
        launcher_profiles=entry.launcher_profiles,
        unified_launcher=bool(entry.launcher_profiles),
        delegated_launcher=True,
        compose_backed=bool(entry.compose),
        multi_variant=(len(variant_names) > 1)
        or (not variant_names and len(entry.launcher_profiles) > 1),
        variant_names=variant_names,
    )
