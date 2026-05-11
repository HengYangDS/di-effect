"""DocOS stale-report CLI binding."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.docos.reporting.stale import generate_stale_report

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate the DocOS stale-document report.', add_completion=False)


@app.command(name='run', help='Generate the DocOS stale-document report.')
def command(
    ctx: typer.Context,
    catalog: str = typer.Option('docs/_meta/catalog.json', '--catalog'),
    ownership: str = typer.Option('docs/_meta/ownership.toml', '--ownership'),
    output: str = typer.Option('var/reports/stale.md', '--output'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Dispatch stale-report generation through the local command runtime."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Generate the stale report from prepared CLI args."""
    generate_stale_report(
        catalog_path=Path(args.catalog),
        ownership_path=Path(args.ownership),
        output_path=Path(args.output),
    )
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
