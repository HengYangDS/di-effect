"""CLI smoke check entrypoint.

Responsibility: Bind the `di-effect repo check cli smoke` command to the smoke workflow.
Usage: run via `di-effect repo check cli smoke` or direct module execution.
Boundary: CLI binding and orchestration only; execution, cache, and reporting live in child modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.metadata.inventory.build import build_cli_inventory
from di_effect_tooling.cli.metadata.inventory.build import filter_cli_inventory_entries
from di_effect_tooling.cli.metadata.smoke_cache import load_smoke_cache
from di_effect_tooling.cli.metadata.smoke_cache import resolve_smoke_cache_enabled
from di_effect_tooling.cli.metadata.smoke_cache import resolve_smoke_cache_path
from di_effect_tooling.cli.metadata.smoke_cache import update_smoke_cache
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import check_entries
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import resolve_check_version
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import resolve_jobs
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import resolve_timeout
from di_effect_tooling.repo.runtime.checks.cli.smoke.reporting import emit_logs
from di_effect_tooling.repo.runtime.checks.cli.smoke.reporting import emit_results
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.cli.smoke')
_EXPLICIT_OPTIONS = {
    'verbose': ('--verbose',),
    'jobs': ('--jobs',),
    'timeout': ('--timeout',),
    'check_version': ('--version', '--no-version'),
    'cache': ('--cache', '--no-cache'),
    'cache_path': ('--cache-path',),
}

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Smoke test command-plane CLI surfaces.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    paths: Annotated[
        tuple[Path, ...],
        cyclopts.Parameter(
            name='*',
            help='CLI command source files or directories to limit smoke checks.',
            show_default=False,
        ),
    ] = (),
    *,
    verbose: Annotated[
        bool,
        cyclopts.Parameter(
            name='--verbose',
            negative=False,
            help='Print command output.',
            show_default=False,
        ),
    ] = False,
    jobs: Annotated[
        int | None,
        cyclopts.Parameter(
            name='--jobs',
            help='Parallel worker count (defaults to CPU-based).',
            show_default=False,
        ),
    ] = None,
    timeout: Annotated[
        float | None,
        cyclopts.Parameter(
            name='--timeout',
            help='Timeout in seconds for each CLI call.',
            show_default=False,
        ),
    ] = None,
    check_version: Annotated[
        bool,
        cyclopts.Parameter(
            name='--version',
            negative='--no-version',
            help='Enable or disable --version smoke checks.',
            show_default=True,
        ),
    ] = True,
    cache: Annotated[
        bool | None,
        cyclopts.Parameter(
            name='--cache',
            negative='--no-cache',
            help='Use cached CLI smoke results when available.',
            show_default=False,
        ),
    ] = None,
    cache_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--cache-path',
            help='Cache file path override.',
            show_default=False,
        ),
    ] = None,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run CLI smoke checks."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the CLI smoke check from a prepared namespace."""
    return _run_cli_smoke_check(require_runtime_namespace(args))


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

main = cyclopts_app_main(app)
