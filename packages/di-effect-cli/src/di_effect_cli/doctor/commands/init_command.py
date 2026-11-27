"""Doctor init command.

Responsibility: Declare the init command of the di-effect CLI.
Usage: Registered by the app builder.
Boundary: Does not implement scaffold generation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.doctor.extensions.scaffold as scaffold
from di_effect_cli.console import rich_print
from di_effect_cli.errors import UsageError
from di_effect_cli.report import render_report_payload
from di_effect_cli.report import section_payload

# ============================================================================
# Public API
# ============================================================================


def register_init_command(app: App) -> None:
    """Register the init command with the di-effect CLI."""
    app.command(init, name="init")


def init(
    *,
    plugin_name: Annotated[
        str,
        Parameter(
            name="--plugin-name",
            help="Create a CLI plugin scaffold with this command name.",
        ),
    ],
    plugin_dir: Annotated[
        str | None,
        Parameter(name="--plugin-dir", help="Output directory for the plugin scaffold."),
    ] = None,
    dry_run: Annotated[
        bool, Parameter(name="--dry-run", help="Preview actions without writing files.")
    ] = False,
    force: Annotated[
        bool, Parameter(name="--force", help="Overwrite existing files or directories.")
    ] = False,
) -> None:
    """Create a CLI plugin scaffold."""
    root = scaffold.find_repo_root() or Path.cwd()
    plugin_path = (
        Path(plugin_dir).expanduser() if plugin_dir else root / "var" / "plugins" / plugin_name
    )
    messages: list[str] = []
    overwrite_preview = plugin_path.exists() and not force and dry_run
    if overwrite_preview:
        messages.append(f"Would overwrite existing plugin directory: {plugin_path} (use --force)")
    try:
        plugin_files = scaffold.scaffold_plugin(
            plugin_path,
            plugin_name,
            force=force or overwrite_preview,
            dry_run=dry_run,
        )
    except ValueError as exc:
        raise UsageError(str(exc)) from exc
    rich_print(_render_init_report(dry_run=dry_run, paths=plugin_files, messages=messages))


# ============================================================================
# Private Helpers
# ============================================================================


def _render_init_report(*, dry_run: bool, paths: list[Path], messages: list[str]) -> str:
    """Render what the scaffold wrote, or would write in a preview."""
    sections = [
        section_payload(
            "Summary",
            rows=[
                ("Mode", "preview" if dry_run else "apply"),
                ("Files", len(paths)),
                ("Messages", len(messages)),
            ],
        ),
        section_payload("Planned" if dry_run else "Created", bullets=[str(path) for path in paths]),
    ]
    if messages:
        sections.append(section_payload("Messages", bullets=messages))
    return render_report_payload("Init Preview" if dry_run else "Init Results", sections)
