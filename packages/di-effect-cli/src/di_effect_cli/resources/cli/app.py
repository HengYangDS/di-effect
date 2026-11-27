"""Resources command group.

Responsibility: assemble the ``resources`` command group from the resource CLI modules.
Usage: mount ``resources_app`` on the product console app, or call ``main(argv)``.
Boundary: registration only; command declarations live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from cyclopts import App

import di_effect_cli.resources.cli.locations as locations
import di_effect_cli.resources.cli.plugin_manifest_schema as plugin_manifest_schema
import di_effect_cli.resources.cli.schema.control as schema_control
import di_effect_cli.resources.cli.tool.commands as commands
import di_effect_cli.resources.cli.uris.control as uris_control
from di_effect_cli.resources.cli.entry import run_cli_app

# ============================================================================
# CLI
# ============================================================================

resources_app = App(name="resources", help="Resource pack helpers.", version_flags=())
commands.register_commands(resources_app)
resources_app.command(schema_control.main, name="schema")
resources_app.command(uris_control.run, name="uris")
resources_app.command(locations.main, name="locations")
resources_app.command(plugin_manifest_schema.main, name="plugin-manifest-schema")

# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run the resources group on one argument vector and return its exit code."""
    return run_cli_app(resources_app, argv)
