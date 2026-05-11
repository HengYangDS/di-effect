"""Run fast doc checks on changed Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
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

AUTO_OPTIMIZE_OPTION = typer.Option(
    False,
    '--auto-optimize/--no-auto-optimize',
    help='Run docs opportunity scan (detect-only) before fast checks.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    doc_jobs: Optional[int] = DOC_JOBS_OPTION,
    jobs: Optional[int] = JOBS_OPTION,
    mermaid_jobs: Optional[int] = MERMAID_JOBS_OPTION,
    mermaid_cache: Optional[bool] = MERMAID_CACHE_OPTION,
    mermaid_config: Optional[str] = MERMAID_CONFIG_OPTION,
    auto_optimize: bool = AUTO_OPTIMIZE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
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
