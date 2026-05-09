"""Resource URI CLI control.

Responsibility: expose resource URI validation through Typer and callable entrypoints.
Usage: imported by command-plane and package resources surfaces.
Boundary: CLI binding only; URI validation logic lives in repo.resource.uris.check.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import run_app
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.resource.uris.check import run_resource_uri_check
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_path_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional files or directories to scan instead of the default repo scope.',
)

app = typer.Typer(help='Validate resource URIs referenced in repo files.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
) -> int:
    """Run the resource URI validation check."""
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=_run_resource_uri_check,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_resource_uri_check(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    return run_resource_uri_check(namespace_path_list(runtime_args, 'paths'))


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('resources.uris'),
) -> int:
    """CLI entrypoint."""
    if argv is not None:
        sys.argv = [command_name, *list(argv)]
    return run_app(app)
