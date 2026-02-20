#!/usr/bin/env python3
"""Compare benchmark results against baseline."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Compare benchmark results against baseline.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

BENCHMARKS_DIR = Path('var/benchmarks')
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
BASELINE_FILE = BENCHMARKS_DIR / '.baseline/current.json'

DEFAULT_THRESHOLD = 0.20  # 20% regression threshold
IMPROVEMENT_THRESHOLD = -0.05  # 5% improvement threshold

# CLI option defaults
_THRESHOLD_OPTION = typer.Option(
    DEFAULT_THRESHOLD,
    '--threshold',
    help='Regression threshold (default: 0.20 = 20%%).',
)
_FAIL_OPTION = typer.Option(
    False,
    '--fail',
    help='Exit 1 if any regressions found.',
)
_CURRENT_OPTION = typer.Option(
    None,
    '--current',
    help='Current results JSON.',
)
_BASELINE_OPTION = typer.Option(
    None,
    '--baseline',
    help='Baseline results JSON.',
)

# ============================================================================
# Helpers
# ============================================================================


def load_results(path: Path) -> Dict:
    """Load pytest-benchmark JSON results.

    Args:
        path: Path to JSON file.

    Returns:
        Parsed JSON data.
    """
    if not path.exists():
        raise FileNotFoundError(f'Results not found: {path}')

    with open(path) as f:
        return json.load(f)


def extract_benchmarks(data: Dict) -> Dict[str, float]:
    """Extract benchmark name->median time mapping.

    Args:
        data: pytest-benchmark JSON data.

    Returns:
        Dict mapping benchmark names to median execution time (seconds).
    """
    results = {}
    for bench in data.get('benchmarks', []):
        name = bench['name']
        # pytest-benchmark stores times in seconds
        median = bench['stats']['median']
        results[name] = median

    return results


def compare_results(
    current: Dict[str, float], baseline: Dict[str, float], threshold: float
) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    """Compare current results against baseline.

    Args:
        current: Current benchmark results.
        baseline: Baseline benchmark results.
        threshold: Regression threshold (0.2 = 20%).

    Returns:
        Tuple of (regressions, improvements, unchanged).
    """
    regressions = []
    improvements = []
    unchanged = []

    for name, current_time in current.items():
        if name not in baseline:
            # New benchmark
            continue

        baseline_time = baseline[name]
        delta = current_time - baseline_time
        ratio = delta / baseline_time if baseline_time > 0 else 0

        item = {
            'name': name,
            'current': current_time * 1000,  # Convert to ms for display
            'baseline': baseline_time * 1000,
            'delta_ms': delta * 1000,
            'ratio': ratio,
        }

        if ratio > threshold:
            regressions.append(item)
        elif ratio < IMPROVEMENT_THRESHOLD:
            improvements.append(item)
        else:
            unchanged.append(item)

    return regressions, improvements, unchanged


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


def print_results(regressions: List[Dict], improvements: List[Dict], unchanged: List[Dict]) -> None:
    """Print comparison results.

    Args:
        regressions: Regression items.
        improvements: Improvement items.
        unchanged: Unchanged items.
    """
    print('\n' + '=' * 80)
    print('BENCHMARK COMPARISON')
    print('=' * 80)

    if regressions:
        print('\nREGRESSIONS ({0}):\n'.format(len(regressions)))
        for item in sorted(regressions, key=lambda x: x['ratio'], reverse=True):
            print(
                f'  {item["name"]:<50} '
                f'{item["baseline"]:>8.2f}ms -> {item["current"]:>8.2f}ms '
                f'({item["ratio"]:>+6.1%})'
            )

    if improvements:
        print('\nIMPROVEMENTS ({0}):\n'.format(len(improvements)))
        for item in sorted(improvements, key=lambda x: x['ratio']):
            print(
                f'  {item["name"]:<50} '
                f'{item["baseline"]:>8.2f}ms -> {item["current"]:>8.2f}ms '
                f'({item["ratio"]:>+6.1%})'
            )

    if unchanged:
        print('\nUNCHANGED ({0}):\n'.format(len(unchanged)))
        for item in sorted(unchanged, key=lambda x: x['current']):
            print(f'  {item["name"]:<50} {item["current"]:>8.2f}ms (~{item["ratio"]:>+5.1%})')

    # Summary
    total = len(regressions) + len(improvements) + len(unchanged)
    print('\n' + '=' * 80)
    print(
        f'SUMMARY: {len(improvements)} improved, '
        f'{len(regressions)} regressed, '
        f'{len(unchanged)} unchanged ({total} total)'
    )
    print('=' * 80 + '\n')


@app.command()
def run(
    ctx: typer.Context,
    threshold: float = _THRESHOLD_OPTION,
    fail: bool = _FAIL_OPTION,
    current: Optional[Path] = _CURRENT_OPTION,
    baseline: Optional[Path] = _BASELINE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Compare benchmark results against baseline."""
    _apply_options(ctx, config_path, config_section, log_json)

    # Use defaults if not specified
    current_path = current or LATEST_FILE
    baseline_path = baseline or BASELINE_FILE

    try:
        current_data = load_results(current_path)
        baseline_data = load_results(baseline_path)
    except FileNotFoundError as exc:
        typer.echo('Error: {0}'.format(exc), err=True)
        typer.echo('Run benchmarks first:', err=True)
        typer.echo(
            '  pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json',
            err=True,
        )
        typer.echo('Or create baseline:', err=True)
        typer.echo('  python scripts/benchmarks/baseline.py save initial', err=True)
        raise typer.Exit(code=1) from None

    current_results = extract_benchmarks(current_data)
    baseline_results = extract_benchmarks(baseline_data)

    regressions, improvements, unchanged = compare_results(
        current_results,
        baseline_results,
        threshold,
    )

    print_results(regressions, improvements, unchanged)

    if fail and regressions:
        raise typer.Exit(code=1)
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
