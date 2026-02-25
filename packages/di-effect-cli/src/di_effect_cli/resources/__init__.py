"""Resources CLI namespace.

Responsibility: Expose resource CLI registration helpers.
Usage: Imported by CLI app wiring.
Boundary: Does not execute resource commands.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_cli.resources import commands as _commands

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_resources_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_resources_command(app: Any, typer: Any) -> None:
    """Register resource commands on the CLI app.

    Args:
        app (Any): Typer app to register commands on.
        typer (Any): Typer module for CLI options.
    """
    _commands.register_resources_command(app, typer)
