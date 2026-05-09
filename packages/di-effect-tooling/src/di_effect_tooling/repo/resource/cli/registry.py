"""Resource registry CLI.

Responsibility: expose package-owned resource registry generation and verification.
Usage: invoke from package CLI surfaces or governance automation.
Boundary: CLI binding only; generation logic lives in resource catalog generation control.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_tooling.repo.resource.catalog.generation.defaults as defaults
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.resource.catalog.generation.control import run_registry

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate resource registry and lock files from tracked resource packs.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    packs_root: str = typer.Option(
        str(defaults.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(defaults.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock: str = typer.Option(
        str(defaults.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        defaults.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    check: bool = check_option(help_text='Check whether outputs are up to date.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the resource registry generate/check workflow."""
    return run_local_prepared_command(locals(), runner=run_registry)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
