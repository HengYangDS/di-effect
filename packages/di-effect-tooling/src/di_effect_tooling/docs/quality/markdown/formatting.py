"""Canonical markdown formatting CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.runtime_support.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run canonical markdown formatting checks.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Markdown files or directories to check.')


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    check: bool = check_option(help_text=None),
    include_ssot: bool = typer.Option(False, '--include-ssot'),
    cache: Optional[bool] = cache_option(
        'Use cache to skip markdown format checks when inputs are unchanged.',
    ),
    cache_path: Optional[str] = CACHE_PATH_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command workflow."""
    return run_prepared_command(
        locals(),
        overrides={'path_glob_matcher': matches_any_path_glob},
        post_prepare=apply_scoped_target_paths,
        runner=_run_markdown_conventions_scan,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_markdown_conventions_scan(args: object) -> int:
    return run_simple_scan(args, title='Markdown conventions')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
