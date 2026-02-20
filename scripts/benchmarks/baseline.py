#!/usr/bin/env python3
"""Manage benchmark baseline snapshots."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Manage benchmark baseline snapshots.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

BENCHMARKS_DIR = Path('var/benchmarks')
BASELINE_DIR = BENCHMARKS_DIR / '.baseline'
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
CURRENT_BASELINE = BASELINE_DIR / 'current.json'
CURRENT_NAME_FILE = BASELINE_DIR / 'current.txt'

# ============================================================================
# Helpers
# ============================================================================


def _apply_options(
    ctx: typer.Context,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
) -> None:
    """Apply shared CLI options."""
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )


def _write_current_name(name: str) -> None:
    """Persist current baseline name for non-symlink environments."""
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    CURRENT_NAME_FILE.write_text(name + '\n', encoding='utf-8')


def _read_current_name() -> Optional[str]:
    """Return the current baseline name, if available."""
    if CURRENT_BASELINE.is_symlink():
        try:
            return CURRENT_BASELINE.resolve().name
        except OSError:
            return None
    if CURRENT_NAME_FILE.exists():
        name = CURRENT_NAME_FILE.read_text(encoding='utf-8').strip()
        return name or None
    return None


def _update_current_baseline(target: Path) -> None:
    """Update the current baseline pointer."""
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    if CURRENT_BASELINE.exists() or CURRENT_BASELINE.is_symlink():
        CURRENT_BASELINE.unlink()
    try:
        CURRENT_BASELINE.symlink_to(target.name)
    except (OSError, NotImplementedError):
        shutil.copy(target, CURRENT_BASELINE)
    _write_current_name(target.name)


def save_baseline(name: str) -> None:
    """Save current results as a new baseline snapshot."""
    if not LATEST_FILE.exists():
        typer.echo('Error: No latest results found at {0}'.format(LATEST_FILE))
        typer.echo(
            'Run benchmarks first: pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json'
        )
        raise typer.Exit(code=1)

    BASELINE_DIR.mkdir(parents=True, exist_ok=True)

    existing = list(BASELINE_DIR.glob('[0-9][0-9][0-9][0-9]_*.json'))
    next_num = len(existing) + 1

    timestamp = datetime.now(tz=timezone.utc).strftime('%Y%m%d')
    filename = '{0:04d}_{1}_{2}.json'.format(next_num, name, timestamp)
    target = BASELINE_DIR / filename

    shutil.copy(LATEST_FILE, target)
    _update_current_baseline(target)

    typer.echo('Baseline saved: {0}'.format(target.name))
    typer.echo('Current baseline updated to: {0}'.format(filename))

    with target.open('r', encoding='utf-8') as handle:
        data = json.load(handle)
    benchmarks = data.get('benchmarks', [])
    typer.echo('Baseline contains {0} benchmarks'.format(len(benchmarks)))


def list_baselines() -> None:
    """List all available baseline snapshots."""
    if not BASELINE_DIR.exists():
        typer.echo('No baselines found.')
        return

    baselines = sorted(BASELINE_DIR.glob('[0-9][0-9][0-9][0-9]_*.json'))

    if not baselines:
        typer.echo('No baselines found.')
        return

    current_target = _read_current_name()

    typer.echo('Available baselines:')
    for baseline in baselines:
        marker = ' (current)' if baseline.name == current_target else ''
        size_kb = baseline.stat().st_size / 1024

        with baseline.open('r', encoding='utf-8') as handle:
            data = json.load(handle)
        count = len(data.get('benchmarks', []))

        typer.echo(
            '  {0:<50} {1:>3} benchmarks, {2:.1f}KB{3}'.format(
                baseline.name,
                count,
                size_kb,
                marker,
            )
        )


def set_baseline(number: int) -> None:
    """Set a specific baseline as current.

    Args:
        number: Baseline number (e.g., 1 for 0001_*.json).
    """
    pattern = f'{number:04d}_*.json'
    matches = list(BASELINE_DIR.glob(pattern))

    if not matches:
        typer.echo('Error: No baseline found matching {0}'.format(pattern))
        raise typer.Exit(code=1)

    if len(matches) > 1:
        typer.echo('Error: Multiple baselines found matching {0}'.format(pattern))
        raise typer.Exit(code=1)

    target = matches[0]

    _update_current_baseline(target)
    typer.echo('Current baseline set to: {0}'.format(target.name))


@app.command()
def save(
    ctx: typer.Context,
    name: str = typer.Argument(..., help='Baseline name (e.g., initial).'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Save the latest benchmark results as a baseline."""
    _apply_options(ctx, config_path, config_section, log_json)
    save_baseline(name)
    return 0


@app.command(name='list')
def list_command(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """List available baselines."""
    _apply_options(ctx, config_path, config_section, log_json)
    list_baselines()
    return 0


@app.command()
def set(
    ctx: typer.Context,
    number: int = typer.Argument(..., help='Baseline number (e.g., 1 for 0001_*.json).'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Set a specific baseline as current."""
    _apply_options(ctx, config_path, config_section, log_json)
    set_baseline(number)
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
