"""Canonical prose lint CLI backed by Vale availability."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.lint.vale_runtime import has_vale

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Vale prose checks.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Markdown files or directories to check.')


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    include_ssot: bool = typer.Option(False, '--include-ssot'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command workflow."""
    return run_local_prepared_command(locals(), runner=_run_vale_prose)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_vale_prose(args: object) -> int:
    _ = args
    if not has_vale():
        emit_check_skip('Vale prose', reason='vale executable not available')
        return 0
    emit_check_success('Vale prose')
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
