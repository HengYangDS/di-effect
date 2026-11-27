"""Resource URI CLI control.

Responsibility: expose resource URI validation as a command and a callable entrypoint.
Usage: register ``run`` as the ``uris`` command of the resources group.
Boundary: CLI binding only; URI validation logic lives in the resource URI check.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

from di_effect_cli.resources.cli.entry import ProjectRoot
from di_effect_cli.resources.cli.entry import run_cli_app
from di_effect_cli.resources.roots import resolve_root
from di_effect_cli.resources.targets import merge_target_paths
from di_effect_cli.resources.uris.check import run_resource_uri_check

# ============================================================================
# CLI
# ============================================================================

app = App(
    name="uris",
    help="Validate resource URIs referenced in repo files.",
    version_flags=(),
)


@app.default
def run(
    *paths: Annotated[
        Path,
        Parameter(help="Optional files or directories to scan instead of the default repo scope."),
    ],
    targets_file: Annotated[
        Path | None,
        Parameter(name="--targets-file", help="File containing newline-delimited target paths."),
    ] = None,
    project_root: ProjectRoot = None,
) -> int:
    """Validate resource URIs referenced in repo files."""
    root = resolve_root(project_root)
    return run_resource_uri_check(root, merge_target_paths(root, paths, targets_file))


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run the resource URI check on one argument vector and return its exit code."""
    return run_cli_app(app, argv)
