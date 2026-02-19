"""Doctor Typer application wiring.

Responsibility: Wire doctor command registrations into a Typer app.
Usage: Use to construct the doctor CLI application.
Boundary: Does not execute commands or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.cli import require_typer
from di_effect_cli.doctor import plugins
from di_effect_cli.doctor.commands.config_command import register_config_command
from di_effect_cli.doctor.commands.graph import register_graph_command
from di_effect_cli.doctor.commands.init_command import register_init_command
from di_effect_cli.doctor.commands.plan import register_plan_command
from di_effect_cli.doctor.commands.plugins import register_plugins_command

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _build_app():
    """Build app."""
    typer = require_typer('doctor')
    app = typer.Typer(help='di-effect diagnostics')
    doctor = typer.Typer(help='Diagnostics commands')

    register_graph_command(doctor, typer)
    register_plan_command(doctor, typer)
    register_plugins_command(doctor, typer)
    register_config_command(doctor, typer)
    register_init_command(app, typer)

    app.add_typer(doctor, name='doctor')
    plugins._register_plugins(app, typer)
    return app
