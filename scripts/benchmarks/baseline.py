#!/usr/bin/env python3
"""Manage benchmark baseline snapshots.

Baselines are used for regression detection. This script helps create
and manage versioned baseline snapshots.

Usage:
    python -m scripts.benchmarks.baseline save <name>
    python -m scripts.benchmarks.baseline list
    python -m scripts.benchmarks.baseline set <number>
"""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import CLIError
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


BENCHMARKS_DIR = SCRIPT_ROOT / 'var' / 'benchmarks'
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
    """Apply shared CLI configuration defaults."""
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )


@app.command()
def save_baseline(name: str) -> None:
    """Save current results as a new baseline snapshot.

    Args:
        name: Descriptive name for the baseline (e.g., 'initial', 'optimization_v2').

    Raises:
        CLIError: When the latest benchmark snapshot is missing.
    """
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
    timestamp = datetime.now().strftime('%Y%m%d')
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
    with open(target) as f:
        data = json.load(f)
        benchmarks = data.get('benchmarks', [])
        emit_line(f'\nBaseline contains {len(benchmarks)} benchmarks')


# ============================================================================
# Helpers
# ============================================================================


def _list_baselines() -> None:
    """List all available baseline snapshots."""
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
        with open(baseline) as f:
            data = json.load(f)
            count = len(data.get('benchmarks', []))

        emit_line(f'  {baseline.name:<50} {count:>3} benchmarks, {size_kb:.1f}KB{marker}')


def _set_baseline(number: int) -> None:
    """Set a specific baseline as current.

    Args:
        number: Baseline number (e.g., 1 for 0001_*.json).

    Raises:
        CLIError: When the baseline number does not resolve uniquely.
    """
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


def _save(name: str) -> None:
    """Save current results as a new baseline snapshot."""
    save_baseline(name)


def _list_() -> None:
    """List all available baseline snapshots."""
    _list_baselines()


def _set(number: int) -> None:
    """Set a specific baseline as current."""
    _set_baseline(number)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
