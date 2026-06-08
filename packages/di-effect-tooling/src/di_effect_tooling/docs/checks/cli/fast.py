"""Run fast doc checks on changed Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.runtime.command import run_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.docs.checks.fast import run_fast_doc_checks

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run fast doc checks on changed Markdown files.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to git diff).',
)

BASE_OPTION = base_ref_option('Git base ref for diff when no paths are provided.')

HEAD_OPTION = head_ref_option('Git head ref for diff when no paths are provided.')

DOC_JOBS_OPTION = typer.Option(
    None,
    '--doc-jobs',
    help='Override doc link check parallelism.',
)

JOBS_OPTION = typer.Option(
    None,
    '--jobs',
    help='Override parallel command workers.',
)

MERMAID_JOBS_OPTION = typer.Option(
    None,
    '--mermaid-jobs',
    help='Override Mermaid render parallelism.',
)

MERMAID_CACHE_OPTION = typer.Option(
    None,
    '--mermaid-cache/--no-mermaid-cache',
    help='Enable/disable Mermaid render cache.',
)

MERMAID_CONFIG_OPTION = typer.Option(
    None,
    '--mermaid-config',
    help='Mermaid CLI config file path override.',
)

AUTO_OPTIMIZE_OPTION = false_option(
    '--auto-optimize/--no-auto-optimize',
    help='Run docs opportunity scan (detect-only) before fast checks.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: list[Path] = PATHS_ARGUMENT,
    base: str | None = BASE_OPTION,
    head: str | None = HEAD_OPTION,
    doc_jobs: int | None = DOC_JOBS_OPTION,
    jobs: int | None = JOBS_OPTION,
    mermaid_jobs: int | None = MERMAID_JOBS_OPTION,
    *,
    mermaid_cache: bool | None = MERMAID_CACHE_OPTION,
    mermaid_config: str | None = MERMAID_CONFIG_OPTION,
    auto_optimize: bool = AUTO_OPTIMIZE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run fast doc checks on selected Markdown files."""
    return run_prepared_command(
        locals(),
        runner=run_fast_doc_checks,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
