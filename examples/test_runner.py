"""Test runner for all di-effect examples.

Run: python -m examples.test_runner
"""

import importlib
import sys
import time
from typing import List
from typing import Tuple

# ============================================================================
# Config
# ============================================================================

EXAMPLES = [
    # Contracts - Result
    'examples.contracts.result.basics',
    'examples.contracts.result.composition',
    # Contracts - Injector
    'examples.contracts.injector.registration',
    'examples.contracts.injector.scopes',
    # Contracts - Effect
    'examples.contracts.effect.basics',
    # Contracts - Computation
    'examples.contracts.computation.basics',
    # Quickstart
    'examples.quickstart.basic_di',
    'examples.quickstart.result_handling',
    'examples.quickstart.scoped_services',
    'examples.quickstart.effect_composition',
    'examples.quickstart.real_world_example',
    # Tools - Patterns
    'examples.tools.patterns.factory_pattern',
]

# ============================================================================
# Test Runner
# ============================================================================


def run_example(module_name: str) -> Tuple[bool, float, str]:
    """Run a single example and return success, duration, error."""
    start = time.time()
    try:
        # Redirect stdout to suppress output
        import io

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()

        # Import and run
        module = importlib.import_module(module_name)
        if hasattr(module, 'main'):
            module.main()

        # Restore stdout
        sys.stdout = old_stdout

        duration = time.time() - start
        return True, duration, ''
    except Exception as e:
        sys.stdout = old_stdout
        duration = time.time() - start
        return False, duration, str(e)


def main() -> None:
    """Run all examples and report results."""
    print('=' * 80)
    print('di-effect Examples Test Runner')
    print('=' * 80)
    print()

    results: List[Tuple[str, bool, float, str]] = []

    for i, module_name in enumerate(EXAMPLES, 1):
        short_name = module_name.replace('examples.', '')
        print(f'[{i:2d}/{len(EXAMPLES)}] Testing {short_name}...', end=' ', flush=True)

        success, duration, error = run_example(module_name)
        results.append((short_name, success, duration, error))

        if success:
            print(f'[OK] PASS ({duration:.2f}s)')
        else:
            print(f'[FAIL] ({duration:.2f}s)')
            if error:
                print(f'      Error: {error[:80]}')

    print()
    print('=' * 80)
    print('Test Summary')
    print('=' * 80)

    passed = sum(1 for _, success, _, _ in results if success)
    failed = len(results) - passed
    total_time = sum(duration for _, _, duration, _ in results)

    print(f'Total:   {len(results)}')
    print(f'Passed:  {passed}')
    print(f'Failed:  {failed}')
    print(f'Time:    {total_time:.2f}s')
    print()

    if failed > 0:
        print('Failed examples:')
        for name, success, _, error in results:
            if not success:
                print(f'  - {name}')
                if error:
                    print(f'    {error}')
        print()
        sys.exit(1)
    else:
        print('All examples passed! [OK]')
        sys.exit(0)


if __name__ == '__main__':
    main()
