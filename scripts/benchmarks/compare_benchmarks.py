"""Compare benchmark results against a baseline JSON report."""

import json
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


MIN_ARG_COUNT = 3


def _load_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f'Benchmark file not found: {path}')
    return json.loads(path.read_text(encoding='utf-8'))


def _extract_results(report: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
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
    if (
        current_report.get('platform') != baseline_report.get('platform')
        or current_report.get('python_version') != baseline_report.get('python_version')
    ):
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
            regressions.append({
                'test': name,
                'baseline_ms': base_ms,
                'current_ms': curr_ms,
                'regression_pct': regression * 100.0,
            })

    return {
        'baseline': baseline_report.get('timestamp'),
        'current': current_report.get('timestamp'),
        'max_regression_ratio': max_regression_ratio,
        'regressions': regressions,
        'regression_count': len(regressions),
        'skipped': False,
    }


def _parse_args(argv: list) -> Tuple[Path, Path, float, bool]:
    if len(argv) < MIN_ARG_COUNT:
        raise SystemExit('Usage: compare_benchmarks.py <current.json> <baseline.json> [--fail] [--max=0.20]')
    current = Path(argv[1])
    baseline = Path(argv[2])
    fail = '--fail' in argv
    max_ratio = 0.20
    for item in argv[3:]:
        if item.startswith('--max='):
            max_ratio = float(item.split('=', 1)[1])
    return current, baseline, max_ratio, fail


def main(argv: list) -> int:
    current_path, baseline_path, max_ratio, fail = _parse_args(argv)
    current_report = _load_json(current_path)
    baseline_report = _load_json(baseline_path)

    result = compare_benchmarks(current_report, baseline_report, max_regression_ratio=max_ratio)
    print(json.dumps(result, indent=2))
    if fail and result['regression_count'] > 0:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
