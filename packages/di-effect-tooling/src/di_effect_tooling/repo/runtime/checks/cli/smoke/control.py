"""CLI smoke check entrypoint.

Responsibility: Bind the `di-effect repo check cli smoke` command to the smoke workflow.
Usage: run via `di-effect repo check cli smoke` or direct module execution.
Boundary: CLI binding and orchestration only; execution, cache, and reporting live in child modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.metadata.inventory.build import build_cli_inventory
from di_effect_tooling.cli.metadata.inventory.build import filter_cli_inventory_entries
from di_effect_tooling.cli.metadata.smoke_cache import load_smoke_cache
from di_effect_tooling.cli.metadata.smoke_cache import resolve_smoke_cache_enabled
from di_effect_tooling.cli.metadata.smoke_cache import resolve_smoke_cache_path
from di_effect_tooling.cli.metadata.smoke_cache import update_smoke_cache
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.runtime_support.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import check_entries
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import resolve_check_version
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import resolve_jobs
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import resolve_timeout
from di_effect_tooling.repo.runtime.checks.cli.smoke.reporting import emit_logs
from di_effect_tooling.repo.runtime.checks.cli.smoke.reporting import emit_results
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Smoke test command-plane CLI surfaces.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI command source files or directories to limit smoke checks.',
)


@app.command()
def run(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, '--verbose', help='Print command output.'),
    jobs: Optional[int] = typer.Option(
        None,
        '--jobs',
        help='Parallel worker count (defaults to CPU-based).',
    ),
    timeout: Optional[float] = typer.Option(
        None,
        '--timeout',
        help='Timeout in seconds for each CLI call.',
    ),
    check_version: bool = typer.Option(
        True,
        '--version/--no-version',
        help='Enable or disable --version smoke checks.',
    ),
    cache: Optional[bool] = cache_option(
        'Use cached CLI smoke results when available.',
    ),
    cache_path: Optional[str] = CACHE_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run CLI smoke checks."""
    return run_local_prepared_command(locals(), runner=_run_cli_smoke_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cli_smoke_check(args: RuntimeNamespace) -> int:
    root = repo_root()
    env = apply_pythonpath()
    args.timeout = resolve_timeout(args.timeout)
    args.check_version = resolve_check_version(args.check_version)

    cache_enabled = resolve_smoke_cache_enabled(args.cache)
    cache_path = resolve_smoke_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = load_smoke_cache(cache_path) if cache_enabled else None

    entries = build_cli_inventory(root)
    if args.paths:
        entries = filter_cli_inventory_entries(entries, root, args.paths)
    if not entries:
        emit_check_skip('CLI smoke', reason='no CLI entries to check')
        return 0

    failures, logs, timings = check_entries(
        entries,
        env=env,
        root=root,
        args=args,
        jobs=resolve_jobs(len(entries), args.jobs),
        cache_entries=cache_entries,
        use_cache=cache_enabled,
    )
    emit_logs(args.verbose, logs)
    exit_code = emit_results(failures, timings)
    if cache_enabled:
        update_smoke_cache(cache_path=cache_path, cache_entries=cache_entries, timings=timings)
    return exit_code


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
