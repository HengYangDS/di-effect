"""Compare benchmark results against a baseline JSON report."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Compare benchmark results.', add_completion=False)

CURRENT_ARG = typer.Argument(..., help='Current benchmark JSON.')
BASELINE_ARG = typer.Argument(..., help='Baseline benchmark JSON.')
MAX_RATIO_OPT = typer.Option(0.20, '--max', help='Max regression ratio.')
FAIL_OPT = typer.Option(False, '--fail', help='Exit non-zero on regressions.')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _load_json(path: Path) -> Dict[str, Any]:
    """Load JSON."""
    if not path.exists():
        raise FileNotFoundError(f'Benchmark file not found: {path}')
    return json.loads(path.read_text(encoding='utf-8'))


def _extract_results(report: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Internal helper for extract results."""
    results = {}
    for item in report.get('results', []):
        name = item.get('test_name')
        if not name:
            continue
        results[name] = item
    return results


def compare_benchmarks(
    current_report: Dict[str, Any],
    baseline_report: Dict[str, Any],
    *,
    max_regression_ratio: float = 0.20,
) -> Dict[str, Any]:
    if current_report.get('platform') != baseline_report.get('platform') or current_report.get(
        'python_version'
    ) != baseline_report.get('python_version'):
        return {
            'baseline': baseline_report.get('timestamp'),
            'current': current_report.get('timestamp'),
            'max_regression_ratio': max_regression_ratio,
            'regressions': [],
            'regression_count': 0,
            'skipped': True,
            'reason': 'platform or python_version mismatch',
        }

    current = _extract_results(current_report)
    baseline = _extract_results(baseline_report)

    regressions = []
    for name, base_item in baseline.items():
        curr_item = current.get(name)
        if curr_item is None:
            continue
        base_ms = base_item.get('optimized_ms', base_item.get('baseline_ms'))
        curr_ms = curr_item.get('optimized_ms', curr_item.get('baseline_ms'))
        if not base_ms or not curr_ms:
            continue
        regression = (curr_ms - base_ms) / float(base_ms)
        if regression > max_regression_ratio:
            regressions.append(
                {
                    'test': name,
                    'baseline_ms': base_ms,
                    'current_ms': curr_ms,
                    'regression_pct': regression * 100.0,
                }
            )

    return {
        'baseline': baseline_report.get('timestamp'),
        'current': current_report.get('timestamp'),
        'max_regression_ratio': max_regression_ratio,
        'regressions': regressions,
        'regression_count': len(regressions),
        'skipped': False,
    }


@app.command()
def run(
    ctx: typer.Context,
    current: Path = CURRENT_ARG,
    baseline: Path = BASELINE_ARG,
    max_ratio: float = MAX_RATIO_OPT,
    fail: bool = FAIL_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        current=current,
        baseline=baseline,
        max_ratio=max_ratio,
        fail=fail,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(Path(args.current), Path(args.baseline), args.max_ratio, args.fail)


def _run(current_path: Path, baseline_path: Path, max_ratio: float, fail: bool) -> int:
    """Internal helper for run."""
    current_report = _load_json(current_path)
    baseline_report = _load_json(baseline_path)

    result = compare_benchmarks(current_report, baseline_report, max_regression_ratio=max_ratio)
    print(json.dumps(result, indent=2))
    if fail and result['regression_count'] > 0:
        return 1
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
