"""Task command lifecycle helpers.

Responsibility: Handle task command layout/bootstrap and board sync support flows.
Usage: Import from `tasks.py` so public task command handlers stay semantically grouped.
Boundary: Owns the dependency-injected lifecycle runners for setup and sync.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_init_with_deps(_args: RuntimeNamespace, *, deps: DynamicValue) -> int:
    """Initialize the control-plane layout and board."""
    paths, exit_code = deps.shared_paths_or_exit()
    if exit_code is not None:
        return exit_code
    deps.ensure_layout(paths=paths)
    deps.sync_active_directive(paths=paths)
    deps.sync_control_plane_views(snapshot=deps.resolve_control_plane_snapshot(paths=paths))
    return 0


def run_sync_with_deps(_args: RuntimeNamespace, *, deps: DynamicValue) -> int:
    """Regenerate the control-plane board view."""
    paths = deps.get_paths()
    deps.sync_active_directive(paths=paths, enforce_single_writer=False)
    deps.sync_control_plane_views(
        snapshot=deps.resolve_control_plane_snapshot(paths=paths),
        emit_coordination_events=False,
        enforce_single_writer=False,
    )
    return 0
