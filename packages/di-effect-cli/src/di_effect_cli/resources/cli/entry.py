"""Resource CLI entry helpers.

Responsibility: declare the shared project-root option and run one resource app on arguments.
Usage: import from resource CLI modules that declare commands or ``main(argv)`` entrypoints.
Boundary: option declaration and exit-code normalization only; commands live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

# ============================================================================
# Types and Constants
# ============================================================================

ProjectRoot = Annotated[
    Path | None,
    Parameter(
        name="--project-root",
        help="Project root that holds resources/ (default: working directory).",
    ),
]

# ============================================================================
# Public API
# ============================================================================


def run_cli_app(app: App, argv: Sequence[str] | None = None) -> int:
    """Run one app and return the exit code it would hand to the shell."""
    try:
        app(None if argv is None else list(argv))
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        return 0 if exc.code is None else 1
    return 0
