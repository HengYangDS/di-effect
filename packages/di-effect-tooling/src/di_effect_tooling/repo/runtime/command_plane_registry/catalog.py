"""Command-plane registry catalog loader.

Responsibility: expose command-plane specs loaded from the CLI-owned registry manifest.
Usage: import from tooling runtime, policy, inventory, and projection code that needs registry specs.
Boundary: read-only projection API only; registry data authority lives under di-effect-cli.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from .manifest import load_command_plane_manifest
from .manifest import resolve_cli_command_plane_registry_manifest_path
from .manifest import validate_command_plane_command_specs
from .model.command_spec import CommandPlaneCommandSpec
from .model.group_spec import CommandPlaneGroupSpec

# ============================================================================
# Public API
# ============================================================================


def iter_command_plane_group_specs() -> Iterable[CommandPlaneGroupSpec]:
    """Yield canonical public command groups."""
    return _COMMAND_PLANE_GROUP_SPECS


def iter_command_plane_command_specs() -> Iterable[CommandPlaneCommandSpec]:
    """Yield canonical public command bindings."""
    return _COMMAND_PLANE_COMMAND_SPECS


# ============================================================================
# Module State
# ============================================================================

_COMMAND_PLANE_GROUP_SPECS, _COMMAND_PLANE_COMMAND_SPECS_RAW = load_command_plane_manifest(
    resolve_cli_command_plane_registry_manifest_path()
)
_COMMAND_PLANE_COMMAND_SPECS = validate_command_plane_command_specs(
    _COMMAND_PLANE_COMMAND_SPECS_RAW
)
