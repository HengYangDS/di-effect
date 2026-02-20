"""Full test runner for all di-effect examples (including optional deps).

Run: python -m examples.test_runner_full
"""

# ruff: noqa: C901, PLR0915

import importlib
import sys
import time
from typing import Dict
from typing import List
from typing import Tuple

# ============================================================================
# Example Categorization
# ============================================================================

CORE_EXAMPLES = {
    # No extra dependencies - always run
    'contracts.result.basics': [],
    'contracts.result.composition': [],
    'contracts.injector.registration': [],
    'contracts.injector.scopes': [],
    'contracts.effect.basics': [],
    'contracts.computation.basics': [],
    'quickstart.basic_di': [],
    'quickstart.result_handling': [],
    'quickstart.scoped_services': [],
    'quickstart.effect_composition': [],
    'quickstart.real_world_example': [],
    'tools.patterns.factory_pattern': [],
}

TOOLS_EXAMPLES = {
    # Require additional packages
    'tools.data.pipeline_spec': ['di_effect_data'],
    'tools.data.pipeline_mermaid': ['di_effect_data'],
    'tools.io.dataframe_io_basic': ['di_effect_dataframe'],
    'tools.connectors.database_and_stream': ['di_effect_db', 'di_effect_stream'],
}

SOLUTIONS_EXAMPLES = {
    # Require multiple packages
    'solutions.web_services.wsgi_service': ['di_effect_web'],
}

# ============================================================================
# Helpers
# ============================================================================


def check_dependencies(deps: List[str]) -> Tuple[bool, List[str]]:
    """Check if required dependencies are available."""
    missing = []
    for dep in deps:
        try:
            importlib.import_module(dep)
        except ImportError:
            missing.append(dep)
    return len(missing) == 0, missing


def run_example(module_name: str) -> Tuple[bool, float, str]:
    """Run a single example and return success, duration, error."""
    start = time.time()
    try:
        import io

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()

        module = importlib.import_module(f'examples.{module_name}')
        if hasattr(module, 'main'):
            module.main()

        sys.stdout = old_stdout
        duration = time.time() - start
        return True, duration, ''
    except Exception as e:
        sys.stdout = old_stdout
        duration = time.time() - start
        return False, duration, str(e)[:100]


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run all examples with dependency checking."""
    print('=' * 80)
    print('di-effect Full Examples Test Runner')
    print('=' * 80)
    print()

    all_examples = {**CORE_EXAMPLES, **TOOLS_EXAMPLES, **SOLUTIONS_EXAMPLES}

    results: Dict[str, Tuple[str, bool, float, str, List[str]]] = {}

    for i, (module_name, deps) in enumerate(all_examples.items(), 1):
        print(f'[{i:2d}/{len(all_examples)}] {module_name}...', end=' ', flush=True)

        # Check dependencies
        has_deps, missing = check_dependencies(deps)

        if not has_deps:
            print(f'[SKIP] Missing: {", ".join(missing)}')
            results[module_name] = ('skip', False, 0.0, f'Missing: {missing}', deps)
            continue

        # Run example
        success, duration, error = run_example(module_name)

        if success:
            print(f'[OK] PASS ({duration:.2f}s)')
            results[module_name] = ('pass', True, duration, '', deps)
        else:
            print(f'[FAIL] ({duration:.2f}s)')
            if error:
                print(f'      {error}')
            results[module_name] = ('fail', False, duration, error, deps)

    # Summary
    print()
    print('=' * 80)
    print('Test Summary')
    print('=' * 80)

    passed = sum(1 for _, (status, _, _, _, _) in results.items() if status == 'pass')
    failed = sum(1 for _, (status, _, _, _, _) in results.items() if status == 'fail')
    skipped = sum(1 for _, (status, _, _, _, _) in results.items() if status == 'skip')
    total_time = sum(duration for _, (_, _, duration, _, _) in results.items())

    print(f'Total:   {len(results)}')
    print(f'Passed:  {passed}')
    print(f'Failed:  {failed}')
    print(f'Skipped: {skipped} (missing dependencies)')
    print(f'Time:    {total_time:.2f}s')
    print()

    # Category breakdown
    print('By Category:')
    print(
        f'  Core:      {sum(1 for k in CORE_EXAMPLES if results.get(k, ("",))[0] == "pass")}/{len(CORE_EXAMPLES)} passed'
    )
    print(
        f'  Tools:     {sum(1 for k in TOOLS_EXAMPLES if results.get(k, ("",))[0] == "pass")}/{len(TOOLS_EXAMPLES)} passed'
    )
    print(
        f'  Solutions: {sum(1 for k in SOLUTIONS_EXAMPLES if results.get(k, ("",))[0] == "pass")}/{len(SOLUTIONS_EXAMPLES)} passed'
    )
    print()

    if failed > 0:
        print('Failed examples:')
        for name, (status, _, _, error, _) in results.items():
            if status == 'fail':
                print(f'  - {name}')
                if error:
                    print(f'    {error}')
        sys.exit(1)

    if skipped > 0:
        print(f'Note: {skipped} examples skipped due to missing dependencies')
        print('Install additional packages to run all examples:')
        print('  pip install -e packages/di-effect-data')
        print('  pip install -e packages/di-effect-dataframe')
        print('  pip install -e packages/di-effect-db')
        print('  pip install -e packages/di-effect-stream')
        print('  pip install -e packages/di-effect-web')

    print()
    if passed == len(all_examples):
        print('All examples passed! [OK]')
    else:
        print(f'Core examples: {passed}/{len(CORE_EXAMPLES)} passed [OK]')

    sys.exit(0 if failed == 0 else 1)


if __name__ == '__main__':
    main()
