"""Doctor Typer application wiring.

Responsibility: Wire doctor command registrations into a Typer app.
Usage: Use to construct the doctor CLI application.
Boundary: Does not execute commands or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

import di_effect_cli.doctor.plugins as plugins
from di_effect_cli.console import require_typer
from di_effect_cli.doctor.commands.bootstrap_commands import register_bootstrap_commands
from di_effect_cli.doctor.commands.config_command import register_config_command
from di_effect_cli.doctor.commands.format import register_format_command
from di_effect_cli.doctor.commands.graph import register_graph_command
from di_effect_cli.doctor.commands.init_command import register_init_command
from di_effect_cli.doctor.commands.plan import register_plan_command
from di_effect_cli.doctor.commands.plugins import register_plugins_command
from di_effect_cli.resources.commands import register_resources_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_app',
]

# ============================================================================
# Public API
# ============================================================================


def build_app() -> Any:
    """Build the doctor CLI Typer app.

    Returns:
        Any: A configured Typer app instance.
    """
    typer = require_typer('doctor')
    app = typer.Typer(help='di-effect diagnostics')
    doctor = typer.Typer(help='Diagnostics commands')

    register_bootstrap_commands(app, typer)
    register_graph_command(doctor, typer)
    register_plan_command(doctor, typer)
    register_plugins_command(doctor, typer)
    register_config_command(doctor, typer)
    register_format_command(doctor, typer)
    register_init_command(app, typer)
    register_resources_command(app, typer)

    app.add_typer(doctor, name='doctor')
    plugins.register_plugins(app, typer)
    return app
