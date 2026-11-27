"""Resource registry CLI.

Responsibility: expose resource registry generation and verification as one command.
Usage: invoke through ``main(argv)``; ``resources lock`` and ``resources check`` are the same
workflow.
Boundary: CLI binding only; generation logic lives in resource catalog generation control.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.resources.catalog.generation.defaults as defaults
from di_effect_cli.resources.catalog.generation.control import RegistryRequest
from di_effect_cli.resources.catalog.generation.control import run_registry
from di_effect_cli.resources.cli.entry import ProjectRoot
from di_effect_cli.resources.cli.entry import run_cli_app
from di_effect_cli.resources.cli.tool.commands import LOCK_DEFAULT
from di_effect_cli.resources.cli.tool.commands import PACKS_ROOT_DEFAULT
from di_effect_cli.resources.cli.tool.commands import REGISTRY_DEFAULT
from di_effect_cli.resources.cli.tool.commands import Lock
from di_effect_cli.resources.cli.tool.commands import PacksRoot
from di_effect_cli.resources.cli.tool.commands import Registry
from di_effect_cli.resources.cli.tool.commands import Release
from di_effect_cli.resources.roots import resolve_root

# ============================================================================
# CLI
# ============================================================================

app = App(
    name="registry",
    help="Generate resource registry and lock files from tracked resource packs.",
    version_flags=(),
)


@app.default
def run(
    *,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    registry: Registry = REGISTRY_DEFAULT,
    lock: Lock = LOCK_DEFAULT,
    release: Release = defaults.DEFAULT_RELEASE,
    check: Annotated[
        bool,
        Parameter(name="--check", negative="", help="Check whether outputs are up to date."),
    ] = False,
    project_root: ProjectRoot = None,
) -> int:
    """Run the resource registry generate/check workflow."""
    request = RegistryRequest(
        packs_root=packs_root, registry=registry, lock=lock, release=release, check=check
    )
    return run_registry(resolve_root(project_root), request)


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run the registry workflow on one argument vector and return its exit code."""
    return run_cli_app(app, argv)
