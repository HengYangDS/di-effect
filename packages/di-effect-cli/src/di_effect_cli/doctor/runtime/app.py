"""di-effect Cyclopts application wiring.

Responsibility: Wire the product commands into one Cyclopts app.
Usage: Use to construct the di-effect CLI application.
Boundary: Does not execute commands or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.doctor.extensions.inspection as plugins
from di_effect_cli.doctor.commands.graph import register_graph_command
from di_effect_cli.doctor.commands.init_command import register_init_command
from di_effect_cli.doctor.commands.plan import register_plan_command
from di_effect_cli.doctor.commands.plugins import register_plugins_command
from di_effect_cli.output import configure_logging

# ============================================================================
# Types and Constants
# ============================================================================

PROG_NAME = "di-effect"
RESOURCES_GROUP = "di_effect_cli.resources.commands:resources"

# ============================================================================
# Public API
# ============================================================================


def build_app() -> App:
    """Build the di-effect CLI and return its entry app.

    The entry app takes the global log option and hands the remaining arguments to the
    product commands and the discovered plugins.
    """
    app = build_product_app()
    plugins.register_plugins(app)
    return _with_log_option(app)


def build_product_app() -> App:
    """Build the product commands: init, the doctor and resources groups, shell completion.

    The resources group is imported when it is first used, so the other commands run
    without the resource implementation.
    """
    app = App(
        name=PROG_NAME,
        help="di-effect diagnostics",
        version_flags=[],
        default_parameter=Parameter(negative=""),
    )
    register_init_command(app)
    app.command(RESOURCES_GROUP, name="resources", help="Resource pack helpers.")
    app.command(build_doctor_command_group())
    app.register_install_completion_command()
    return app


def build_doctor_command_group() -> App:
    """Build the doctor command group."""
    doctor = App(name="doctor", help="Diagnostics commands", version_flags=[])
    register_graph_command(doctor)
    register_plan_command(doctor)
    register_plugins_command(doctor)
    return doctor


# ============================================================================
# Private Helpers
# ============================================================================


def _with_log_option(app: App) -> App:
    """Register the global log option in front of one command tree and return the entry app."""

    @app.meta.default
    def launch(
        *tokens: Annotated[str, Parameter(show=False, allow_leading_hyphen=True)],
        log_json: Annotated[bool, Parameter(name="--log-json", help="Emit JSON logs.")] = False,
    ) -> object:
        """Select the log mode, then run the command."""
        configure_logging(log_json=log_json)
        return app(tokens)

    return app.meta
