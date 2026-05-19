"""CLI-owned command-plane registry catalog.

Responsibility: expose the canonical command-plane manifest hosted by the root CLI package.
Usage: import from root CLI composition code that binds public `di-effect ...` commands.
Boundary: registry data authority only; delegated command implementations stay in package owners.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    load_command_plane_manifest,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    validate_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.group_spec import (
    CommandPlaneGroupSpec,
)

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
    Path(__file__).parents[2] / 'pkgdata' / 'command_plane' / 'registry' / 'catalog.json'
)
_COMMAND_PLANE_COMMAND_SPECS = validate_command_plane_command_specs(
    _COMMAND_PLANE_COMMAND_SPECS_RAW
)
