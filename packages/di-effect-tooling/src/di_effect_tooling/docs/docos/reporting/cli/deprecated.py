"""DocOS deprecated-document proposal CLI binding."""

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
from di_effect_tooling.docs.docos.reporting.deprecated import generate_deprecated_proposals
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate DocOS deprecated-document archive proposals.', add_completion=False
)


@app.command(name='run', help='Generate DocOS deprecated-document archive proposals.')
def command(
    ctx: typer.Context,
    catalog: str = typer.Option('docs/_meta/catalog.json', '--catalog'),
    output: str = typer.Option('var/reports/deprecated.md', '--output'),
    threshold: int = typer.Option(180, '--threshold'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Dispatch deprecated proposal generation through the local command runtime."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Generate deprecated-document proposals from prepared CLI args."""
    generate_deprecated_proposals(
        catalog_path=Path(args.catalog),
        output_path=Path(args.output),
        root=repo_root(),
        threshold_days=int_value(args.threshold, default=180),
    )
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
