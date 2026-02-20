#!/usr/bin/env python3
"""Compare benchmark results against baseline.

Compares current pytest-benchmark results against a baseline to detect
performance regressions.

Usage:
    python scripts/benchmarks/compare.py                    # Compare against current baseline
    python scripts/benchmarks/compare.py --threshold 0.15   # Allow 15% regression
    python scripts/benchmarks/compare.py --fail             # Exit 1 on any regression
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

# ============================================================================
# Config
# ============================================================================

BENCHMARKS_DIR = Path('var/benchmarks')
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
BASELINE_FILE = BENCHMARKS_DIR / '.baseline/current.json'

DEFAULT_THRESHOLD = 0.20  # 20% regression threshold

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
        elif ratio < -0.05:  # 5% improvement
            improvements.append(item)
        else:
            unchanged.append(item)

    return regressions, improvements, unchanged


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
        print(f'\n❌ REGRESSIONS ({len(regressions)}):\n')
        for item in sorted(regressions, key=lambda x: x['ratio'], reverse=True):
            print(
                f'  {item["name"]:<50} '
                f'{item["baseline"]:>8.2f}ms -> {item["current"]:>8.2f}ms '
                f'({item["ratio"]:>+6.1%})'
            )

    if improvements:
        print(f'\n✓ IMPROVEMENTS ({len(improvements)}):\n')
        for item in sorted(improvements, key=lambda x: x['ratio']):
            print(
                f'  {item["name"]:<50} '
                f'{item["baseline"]:>8.2f}ms -> {item["current"]:>8.2f}ms '
                f'({item["ratio"]:>+6.1%})'
            )

    if unchanged:
        print(f'\n○ UNCHANGED ({len(unchanged)}):\n')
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


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Compare benchmark results against baseline.')
    parser.add_argument(
        '--threshold',
        type=float,
        default=DEFAULT_THRESHOLD,
        help='Regression threshold (default: 0.20 = 20%%)',
    )
    parser.add_argument('--fail', action='store_true', help='Exit 1 if any regressions found')
    parser.add_argument('--current', type=Path, default=LATEST_FILE, help='Current results JSON')
    parser.add_argument(
        '--baseline', type=Path, default=BASELINE_FILE, help='Baseline results JSON'
    )

    args = parser.parse_args()

    # Load results
    try:
        current_data = load_results(args.current)
        baseline_data = load_results(args.baseline)
    except FileNotFoundError as e:
        print(f'Error: {e}', file=sys.stderr)
        print('\nRun benchmarks first:', file=sys.stderr)
        print(
            '  pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json',
            file=sys.stderr,
        )
        print('\nOr create baseline:', file=sys.stderr)
        print('  python scripts/benchmarks/baseline.py save initial', file=sys.stderr)
        sys.exit(1)

    # Extract benchmarks
    current = extract_benchmarks(current_data)
    baseline = extract_benchmarks(baseline_data)

    # Compare
    regressions, improvements, unchanged = compare_results(current, baseline, args.threshold)

    # Print results
    print_results(regressions, improvements, unchanged)

    # Exit code
    if args.fail and regressions:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()
