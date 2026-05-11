"""Doctor CLI entrypoint.

Responsibility: Launch the doctor CLI application.
Usage: Executed as the doctor module entrypoint.
Boundary: No library utilities beyond CLI startup.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.doctor.runtime.app import build_app
from di_effect_cli.doctor.runtime.current_checkout import resolve_current_module_root
from di_effect_cli.doctor.runtime.current_checkout import resolve_entrypoint_repo_root
from di_effect_cli.doctor.runtime.current_checkout import route_current_checkout
from di_effect_tooling.cli.runtime_support.entrypoint import run_app
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the doctor CLI entrypoint."""
    module_root = resolve_current_module_root(Path(__file__))
    repo_root = resolve_entrypoint_repo_root(module_root)
    reroute_exit = route_current_checkout(
        repo_root,
        module_root,
        module_name='di_effect_cli.doctor',
    )
    if reroute_exit is not None:
        return reroute_exit
    app = build_app()
    return run_app(app, prog_name=COMMAND_PLANE_PUBLIC_ENTRYPOINT)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
