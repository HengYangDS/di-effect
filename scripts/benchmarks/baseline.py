#!/usr/bin/env python3
"""Manage benchmark baseline snapshots.

Baselines are used for regression detection. This script helps create
and manage versioned baseline snapshots.

Usage:
    python scripts/benchmarks/baseline.py save <name>    # Save current as baseline
    python scripts/benchmarks/baseline.py list           # List all baselines
    python scripts/benchmarks/baseline.py set <number>   # Set specific baseline as current
"""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

# ============================================================================
# Config
# ============================================================================

BENCHMARKS_DIR = Path('var/benchmarks')
BASELINE_DIR = BENCHMARKS_DIR / '.baseline'
LATEST_FILE = BENCHMARKS_DIR / 'latest.json'
CURRENT_BASELINE = BASELINE_DIR / 'current.json'

# ============================================================================
# Helpers
# ============================================================================


def save_baseline(name: str) -> None:
    """Save current results as a new baseline snapshot.

    Args:
        name: Descriptive name for the baseline (e.g., 'initial', 'optimization_v2').
    """
    if not LATEST_FILE.exists():
        print(f'Error: No latest results found at {LATEST_FILE}')
        print(
            'Run benchmarks first: pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json'
        )
        sys.exit(1)

    # Create baseline directory if needed
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)

    # Find next number
    existing = list(BASELINE_DIR.glob('[0-9][0-9][0-9][0-9]_*.json'))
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

    print(f'✓ Baseline saved: {target.name}')
    print(f'✓ Current baseline updated to: {filename}')

    # Show summary
    with open(target) as f:
        data = json.load(f)
        benchmarks = data.get('benchmarks', [])
        print(f'\nBaseline contains {len(benchmarks)} benchmarks')


def list_baselines() -> None:
    """List all available baseline snapshots."""
    if not BASELINE_DIR.exists():
        print('No baselines found.')
        return

    baselines = sorted(BASELINE_DIR.glob('[0-9][0-9][0-9][0-9]_*.json'))

    if not baselines:
        print('No baselines found.')
        return

    # Find current
    current_target = None
    if CURRENT_BASELINE.exists() and CURRENT_BASELINE.is_symlink():
        current_target = CURRENT_BASELINE.resolve().name

    print('Available baselines:\n')
    for baseline in baselines:
        marker = ' (current)' if baseline.name == current_target else ''
        size_kb = baseline.stat().st_size / 1024

        # Load to get benchmark count
        with open(baseline) as f:
            data = json.load(f)
            count = len(data.get('benchmarks', []))

        print(f'  {baseline.name:<50} {count:>3} benchmarks, {size_kb:.1f}KB{marker}')


def set_baseline(number: int) -> None:
    """Set a specific baseline as current.

    Args:
        number: Baseline number (e.g., 1 for 0001_*.json).
    """
    # Find baseline with this number
    pattern = f'{number:04d}_*.json'
    matches = list(BASELINE_DIR.glob(pattern))

    if not matches:
        print(f'Error: No baseline found matching {pattern}')
        return

    if len(matches) > 1:
        print(f'Error: Multiple baselines found matching {pattern}')
        return

    target = matches[0]

    # Update current symlink
    if CURRENT_BASELINE.exists():
        CURRENT_BASELINE.unlink()
    CURRENT_BASELINE.symlink_to(target.name)

    print(f'✓ Current baseline set to: {target.name}')


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]

    if command == 'save':
        if len(sys.argv) < 3:
            print("Error: 'save' requires a name argument")
            print('Usage: python scripts/benchmarks/baseline.py save <name>')
            sys.exit(1)
        name = sys.argv[2]
        save_baseline(name)

    elif command == 'list':
        list_baselines()

    elif command == 'set':
        if len(sys.argv) < 3:
            print("Error: 'set' requires a number argument")
            print('Usage: python scripts/benchmarks/baseline.py set <number>')
            sys.exit(1)
        number = int(sys.argv[2])
        set_baseline(number)

    else:
        print(f"Error: Unknown command '{command}'")
        print(__doc__)
        sys.exit(1)


if __name__ == '__main__':
    main()
