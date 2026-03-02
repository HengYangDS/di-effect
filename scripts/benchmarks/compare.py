#!/usr/bin/env python3
"""Compare benchmark results against baseline.

Compares current pytest-benchmark results against a baseline to detect
performance regressions.

Usage:
    python -m scripts.benchmarks.compare
    python -m scripts.benchmarks.compare --threshold 0.15
    python -m scripts.benchmarks.compare --fail
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Tuple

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
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
BASELINE_FILE = BENCHMARKS_DIR / '.baseline/current.json'

DEFAULT_THRESHOLD = 0.20  # 20% regression threshold

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Compare benchmark results against baseline.', add_completion=False)

THRESHOLD_OPTION = typer.Option(
    DEFAULT_THRESHOLD,
    '--threshold',
    help='Regression threshold (0.2 = 20%).',
)
FAIL_OPTION = typer.Option(False, '--fail', help='Exit 1 on any regression.')
CURRENT_OPTION = typer.Option(
    LATEST_FILE,
    '--current',
    help='Path to current benchmark results JSON.',
)
BASELINE_OPTION = typer.Option(
    BASELINE_FILE,
    '--baseline',
    help='Path to baseline benchmark results JSON.',
)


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
def run(
    threshold: float = THRESHOLD_OPTION,
    fail: bool = FAIL_OPTION,
    current: Path = CURRENT_OPTION,
    baseline: Path = BASELINE_OPTION,
) -> int:
    """Compare current benchmark results to a baseline.

    Args:
        threshold: Regression threshold (0.2 = 20%).
        fail: Whether to exit non-zero on regressions.
        current: Path to current results JSON.
        baseline: Path to baseline results JSON.

    Returns:
        Exit code (0 on success).

    Raises:
        CLIError: When the regression threshold is exceeded.
    """
    current_data = _load_results(current)
    baseline_data = _load_results(baseline)

    regressions, improvements, unchanged = _compare_results(
        _extract_benchmarks(current_data),
        _extract_benchmarks(baseline_data),
        threshold,
    )
    _print_results(regressions, improvements, unchanged)

    if fail and regressions:
        raise CLIError('Regression threshold exceeded.')

    emit_line('Comparison complete.')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _load_results(path: Path) -> Dict:
    """Load pytest-benchmark JSON results.

    Args:
        path: Path to JSON file.

    Returns:
        Parsed JSON data.

    Raises:
        CLIError: When the JSON results file is missing.
    """
    if not path.exists():
        raise CLIError(
            f'Results not found: {path}',
            hint='Run benchmarks first: pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json',
        )

    with open(path) as handle:
        return json.load(handle)


def _extract_benchmarks(data: Dict) -> Dict[str, float]:
    """Extract benchmark name->median time mapping.

    Args:
        data: pytest-benchmark JSON data.

    Returns:
        Dict mapping benchmark names to median execution time (seconds).

    Notes:
        Internal helper to keep CLI comparison logic focused.
    """
    results: Dict[str, float] = {}
    for bench in data.get('benchmarks', []):
        name = bench['name']
        # pytest-benchmark stores times in seconds
        median = bench['stats']['median']
        results[name] = median

    return results


def _compare_results(
    current: Dict[str, float],
    baseline: Dict[str, float],
    threshold: float,
) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    """Compare current results against baseline.

    Args:
        current: Current benchmark results.
        baseline: Baseline benchmark results.
        threshold: Regression threshold (0.2 = 20%).

    Returns:
        Tuple of (regressions, improvements, unchanged).

    Notes:
        Internal helper to normalize comparison output for reporting.
    """
    regressions: List[Dict] = []
    improvements: List[Dict] = []
    unchanged: List[Dict] = []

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
        elif ratio < -0.05:  # 5% improvement
            improvements.append(item)
        else:
            unchanged.append(item)

    return regressions, improvements, unchanged


def _print_results(
    regressions: List[Dict], improvements: List[Dict], unchanged: List[Dict]
) -> None:
    """Print comparison results.

    Args:
        regressions: Regression items.
        improvements: Improvement items.
        unchanged: Unchanged items.

    Notes:
        Formats output for the CLI summary block.
    """
    emit_line('\n' + '=' * 80)
    emit_line('BENCHMARK COMPARISON')
    emit_line('=' * 80)

    if regressions:
        emit_line(f'\nREGRESSIONS ({len(regressions)}):\n')
        for item in sorted(regressions, key=lambda x: x['ratio'], reverse=True):
            emit_line(
                f'  {item["name"]:<50} '
                f'{item["baseline"]:>8.2f}ms -> {item["current"]:>8.2f}ms '
                f'({item["ratio"]:>+6.1%})'
            )

    if improvements:
        emit_line(f'\nIMPROVEMENTS ({len(improvements)}):\n')
        for item in sorted(improvements, key=lambda x: x['ratio']):
            emit_line(
                f'  {item["name"]:<50} '
                f'{item["baseline"]:>8.2f}ms -> {item["current"]:>8.2f}ms '
                f'({item["ratio"]:>+6.1%})'
            )

    if unchanged:
        emit_line(f'\nUNCHANGED ({len(unchanged)}):\n')
        for item in sorted(unchanged, key=lambda x: x['current']):
            emit_line(f'  {item["name"]:<50} {item["current"]:>8.2f}ms (~{item["ratio"]:>+5.1%})')

    # Summary
    total = len(regressions) + len(improvements) + len(unchanged)
    emit_line('\n' + '=' * 80)
    emit_line(
        f'SUMMARY: {len(improvements)} improved, '
        f'{len(regressions)} regressed, '
        f'{len(unchanged)} unchanged ({total} total)'
    )
    emit_line('=' * 80 + '\n')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
