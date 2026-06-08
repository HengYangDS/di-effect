"""Lease runtime boundary.

Responsibility: expose the semantic runtime modules consumed by public lease commands.
Usage: `leases.py` imports this boundary instead of importing runtime subpackages directly.
Boundary: keep behavior in semantic runtime packages; keep this module as the owner seam.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_cli.control_plane.commands.lease._runtime.acquisition.bootstrap as acquisition_bootstrap
import di_effect_cli.control_plane.commands.lease._runtime.acquisition.command as acquisition_command
import di_effect_cli.control_plane.commands.lease._runtime.acquisition.dependencies as acquisition_dependencies
import di_effect_cli.control_plane.commands.lease._runtime.acquisition.directives as acquisition_directives
import di_effect_cli.control_plane.commands.lease._runtime.acquisition.preconditions as acquisition_preconditions
import di_effect_cli.control_plane.commands.lease._runtime.coordination.actions as coordination_actions
import di_effect_cli.control_plane.commands.lease._runtime.mutation.state as mutation_state
import di_effect_cli.control_plane.commands.lease._runtime.notes.command as notes_command
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_BOUNDARY_FACETS = (
    acquisition_bootstrap,
    acquisition_command,
    acquisition_dependencies,
    acquisition_directives,
    acquisition_preconditions,
    coordination_actions,
    mutation_state,
    notes_command,
)

# ============================================================================
# Public API
# ============================================================================


def lease_runtime_dependencies() -> RuntimeNamespace:
    """Return the patchable lease runtime dependency surface."""
    return acquisition_dependencies.lease_runtime_dependencies()
