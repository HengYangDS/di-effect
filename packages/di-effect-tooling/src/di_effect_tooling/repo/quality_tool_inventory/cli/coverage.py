"""Quality-tool inventory coverage CLI.

Responsibility: expose package-owned coverage validation for quality-tool inventory artifacts.
Usage: invoke from the stable command-plane entrypoint or focused package CLI tests.
Boundary: CLI option binding only; validation logic lives in runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.quality_tool_inventory.policy.coverage import DEFAULT_INVENTORY_PATH
from di_effect_tooling.repo.quality_tool_inventory.policy.coverage import (
    DEFAULT_MAX_UNCOVERED_CHECKS,
)
from di_effect_tooling.repo.quality_tool_inventory.policy.coverage import DEFAULT_MAX_UNCOVERED_RUNS
from di_effect_tooling.repo.quality_tool_inventory.policy.coverage import (
    run_quality_tool_inventory_coverage_check,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate quality tooling inventory coverage.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    inventory: str = typer.Option(
        DEFAULT_INVENTORY_PATH,
        '--inventory',
        help='Quality tooling inventory JSON path.',
    ),
    max_uncovered_checks: int = typer.Option(
        DEFAULT_MAX_UNCOVERED_CHECKS,
        '--max-uncovered-checks',
        help='Maximum allowed uncovered check surfaces count.',
    ),
    max_uncovered_runs: int = typer.Option(
        DEFAULT_MAX_UNCOVERED_RUNS,
        '--max-uncovered-runs',
        help='Maximum allowed uncovered run surfaces count.',
    ),
    warn_only: bool = typer.Option(
        False,
        '--warn-only',
        help='Report violations without failing.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run quality-tool inventory coverage validation."""
    return run_local_prepared_command(locals(), runner=run_quality_tool_inventory_coverage_check)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
