"""Resource helper CLI control surface.

Responsibility: assemble resource-tool command groups and expose the package CLI entrypoint.
Usage: import from package CLI surfaces or resource maintenance automation.
Boundary: registration and app execution only; command callbacks live in semantic sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.resource.cli.tool.commands as commands
from di_effect_tooling.cli.runtime_support.command import prepare_callback_args
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import run_typer_app
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Public API
# ============================================================================


def build_resource_tool_app() -> object:
    """Build the standalone resource-tool Typer app."""
    app = typer.Typer(help='Resource pack helper tooling.', add_completion=False)
    app.callback()(_callback)
    register_resource_tool_commands(app)
    return app


def register_resource_tool_commands(resources: object) -> None:
    """Register resource-tool callbacks on an existing resources Typer group."""
    commands.register_commands(resources)


# ============================================================================
# Private Helpers
# ============================================================================


def _callback(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    prepare_callback_args(locals())


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    return run_typer_app(build_resource_tool_app(), argv)
