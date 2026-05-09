"""Compare benchmark results against baseline.

Compares current pytest-benchmark results against a baseline to detect
performance regressions.

Usage:
    di-effect test benchmark compare
    di-effect test benchmark compare --threshold 0.15
    di-effect test benchmark compare --fail
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

BENCHMARKS_DIR = repo_root() / 'var' / 'benchmarks'
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
BASELINE_FILE = BENCHMARKS_DIR / '.baseline/current.json'
DEFAULT_THRESHOLD = 0.20  # 20% regression threshold
IMPROVEMENT_RATIO_THRESHOLD = -0.05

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
    prepare_cli_args(
        ctx,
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
    """Compare current benchmark results to a baseline."""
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
# Private Helpers
# ============================================================================


def _load_results(path: Path) -> Dict:
    """Load pytest-benchmark JSON results."""
    if not path.exists():
        raise CLIError(
            f'Results not found: {path}',
            hint='Run benchmarks first: pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json',
        )

    return load_json_mapping(path)


def _extract_benchmarks(data: Dict) -> Dict[str, float]:
    """Extract benchmark name->median time mapping.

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
        elif ratio < IMPROVEMENT_RATIO_THRESHOLD:
            improvements.append(item)
        else:
            unchanged.append(item)

    return regressions, improvements, unchanged


def _print_results(
    regressions: List[Dict], improvements: List[Dict], unchanged: List[Dict]
) -> None:
    """Print comparison results.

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

main = typer_app_main(app)
