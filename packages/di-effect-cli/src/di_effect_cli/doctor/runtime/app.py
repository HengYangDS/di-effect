"""Doctor Typer application wiring.

Responsibility: Wire doctor command registrations into a Typer app.
Usage: Use to construct the doctor CLI application.
Boundary: Does not execute commands or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

import di_effect_cli.doctor.extensions.inspection as plugins
from di_effect_cli.command_plane.commands import register_command_plane_commands
from di_effect_cli.console import require_typer
from di_effect_cli.doctor.commands.bootstrap import register_bootstrap_commands
from di_effect_cli.doctor.commands.config_command import register_config_command
from di_effect_cli.doctor.commands.format import register_format_command
from di_effect_cli.doctor.commands.graph import register_graph_command
from di_effect_cli.doctor.commands.init_command import register_init_command
from di_effect_cli.doctor.commands.plan import register_plan_command
from di_effect_cli.doctor.commands.plugins import register_plugins_command
from di_effect_cli.doctor.runtime.current_checkout import route_callback_current_checkout
from di_effect_cli.resources.commands import register_resources_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.entrypoint import typer as runtime_typer
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def build_app() -> TyperApp:
    """Build the doctor CLI Typer app."""
    typer = require_typer('doctor')
    app = typer.Typer(help='di-effect diagnostics')
    doctor = build_doctor_command_group(typer)

    @app.callback()
    def _callback(
        ctx: typer.Context,  # type: ignore[name-defined]
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> None:
        route_callback_current_checkout(
            Path(__file__),
            module_name='di_effect_cli.doctor',
        )
        prepare_cli_args(
            ctx,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        )

    env = register_bootstrap_commands(app, typer)
    register_init_command(app, typer)
    prebuilt_groups = _register_prebuilt_control_plane_group(app)
    prebuilt_groups[('doctor',)] = doctor
    prebuilt_groups[('env',)] = env
    resources = register_resources_command(app, typer)
    prebuilt_groups[('resources',)] = resources
    register_command_plane_commands(app, typer, prebuilt_groups=prebuilt_groups)

    app.add_typer(doctor, name='doctor')
    plugins.register_plugins(app, typer)
    return app


def build_doctor_command_group(typer: TyperModule) -> TyperApp:
    """Build the prebuilt doctor command group used by the command-plane registry."""
    doctor = typer.Typer(help='Diagnostics commands')
    register_graph_command(doctor, typer)
    register_plan_command(doctor, typer)
    register_plugins_command(doctor, typer)
    register_config_command(doctor, typer)
    register_format_command(doctor, typer)
    return doctor


# ============================================================================
# Private Helpers
# ============================================================================


def _register_prebuilt_control_plane_group(app: TyperApp) -> Dict[Tuple[str, ...], TyperApp]:
    """Register the full control-plane app when its optional runtime graph is importable."""
    try:
        from di_effect_cli.control_plane.__main__ import build_app as build_control_plane_app
    except ImportError:
        return {}
    control_plane = build_control_plane_app()
    app.add_typer(control_plane, name='control-plane')
    return {('control-plane',): control_plane}


# ============================================================================
# Module State
# ============================================================================

doctor_app = build_doctor_command_group(runtime_typer)
