"""Manage benchmark baseline snapshots.

Baselines are used for regression detection. This script helps create
and manage versioned baseline snapshots.

Usage:
    di-effect test benchmark baseline save <name>
    di-effect test benchmark baseline list
    di-effect test benchmark baseline set <number>
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.runtime.time import utc_now_format
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

BENCHMARKS_DIR = repo_root() / 'var' / 'benchmarks'
BASELINE_DIR = BENCHMARKS_DIR / '.baseline'
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
CURRENT_BASELINE = BASELINE_DIR / 'current.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage benchmark baseline snapshots.', add_completion=False)


@app.callback()
def _apply_config(
    ctx: typer.Context,
    config_path: str = CONFIG_OPTION,
    config_section: str = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )


@app.command('save')
def save(name: str) -> None:
    """Save current results as a new baseline snapshot."""
    if not LATEST_FILE.exists():
        raise CLIError(
            f'No latest results found at {LATEST_FILE}',
            hint='Run benchmarks first: pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json',
        )

    # Create baseline directory if needed
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)

    # Find next number
    existing = iter_paths_by_root_glob(
        BASELINE_DIR,
        ['[0-9][0-9][0-9][0-9]_*.json'],
        include_dirs=False,
    )
    next_num = len(existing) + 1

    # Create versioned baseline
    timestamp = utc_now_format('%Y%m%d')
    filename = f'{next_num:04d}_{name}_{timestamp}.json'
    target = BASELINE_DIR / filename

    # Copy latest results
    shutil.copy(LATEST_FILE, target)

    # Update 'current' symlink
    if CURRENT_BASELINE.exists():
        CURRENT_BASELINE.unlink()
    CURRENT_BASELINE.symlink_to(target.name)

    emit_line(f'OK: Baseline saved: {target.name}')
    emit_line(f'OK: Current baseline updated to: {filename}')

    # Show summary
    data = mapping_or_empty(load_json_mapping(target))
    benchmarks = data.get('benchmarks')
    benchmark_count = len(benchmarks) if isinstance(benchmarks, list) else 0
    emit_line(f'\nBaseline contains {benchmark_count} benchmarks')


@app.command('list')
def list_() -> None:
    """List all available baseline snapshots."""
    _list_baselines()


@app.command('set')
def set_(number: int) -> None:
    """Set a specific baseline as current."""
    _set_baseline(number)


# ============================================================================
# Private Helpers
# ============================================================================


def _list_baselines() -> None:
    if not BASELINE_DIR.exists():
        emit_line('No baselines found.')
        return

    baselines = sorted(
        iter_paths_by_root_glob(
            BASELINE_DIR,
            ['[0-9][0-9][0-9][0-9]_*.json'],
            include_dirs=False,
        )
    )

    if not baselines:
        emit_line('No baselines found.')
        return

    # Find current
    current_target = None
    if CURRENT_BASELINE.exists() and CURRENT_BASELINE.is_symlink():
        current_target = CURRENT_BASELINE.resolve().name

    emit_line('Available baselines:\n')
    for baseline in baselines:
        marker = ' (current)' if baseline.name == current_target else ''
        size_kb = baseline.stat().st_size / 1024

        # Load to get benchmark count
        data = mapping_or_empty(load_json_mapping(baseline))
        benchmarks = data.get('benchmarks')
        count = len(benchmarks) if isinstance(benchmarks, list) else 0

        emit_line(f'  {baseline.name:<50} {count:>3} benchmarks, {size_kb:.1f}KB{marker}')


def _set_baseline(number: int) -> None:
    """Set a specific baseline as current."""
    # Find baseline with this number
    pattern = f'{number:04d}_*.json'
    matches = iter_paths_by_root_glob(BASELINE_DIR, [pattern], include_dirs=False)

    if not matches:
        raise CLIError(f'No baseline found matching {pattern}')

    if len(matches) > 1:
        raise CLIError(f'Multiple baselines found matching {pattern}')

    target = matches[0]

    # Update current symlink
    if CURRENT_BASELINE.exists():
        CURRENT_BASELINE.unlink()
    CURRENT_BASELINE.symlink_to(target.name)

    emit_line(f'OK: Current baseline set to: {target.name}')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
