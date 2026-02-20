"""Complete test runner for ALL di-effect examples.

Tests both runnable examples (with main()) and importable examples (PoC).

Run: python -m examples.test_runner_complete
"""

# ruff: noqa: C901, PLR0915

import importlib
import sys
import time
from typing import Tuple

# ============================================================================
# Runnable Examples (have main())
# ============================================================================

RUNNABLE_EXAMPLES = [
    # Contracts
    'examples.contracts.result.basics',
    'examples.contracts.result.composition',
    'examples.contracts.injector.registration',
    'examples.contracts.injector.scopes',
    'examples.contracts.effect.basics',
    'examples.contracts.computation.basics',
    # Quickstart
    'examples.quickstart.basic_di',
    'examples.quickstart.result_handling',
    'examples.quickstart.scoped_services',
    'examples.quickstart.effect_composition',
    'examples.quickstart.real_world_example',
    # Tools
    'examples.tools.patterns.factory_pattern',
    'examples.tools.data.pipeline_spec',
    'examples.tools.data.pipeline_mermaid',
    'examples.tools.io.dataframe_io_basic',
    'examples.tools.connectors.database_and_stream',
    # Solutions
    'examples.solutions.web_services.wsgi_service',
]

# ============================================================================
# Importable Examples (PoC - no main(), just import test)
# ============================================================================

IMPORTABLE_EXAMPLES = [
    # Data Platform - CDC
    'examples.solutions.data_platform.cdc.binlog_cdc_pit_poc',
    'examples.solutions.data_platform.cdc.cdc_pit_poc',
    # Data Platform - E2E
    'examples.solutions.data_platform.e2e.quant_daily_e2e',
    # Data Platform - Fusion
    'examples.solutions.data_platform.fusion.multi_sink_poc',
    'examples.solutions.data_platform.fusion.multi_source_fusion_poc',
    'examples.solutions.data_platform.fusion.multi_source_pit_poc',
    # Data Platform - Governance
    'examples.solutions.data_platform.governance.datahub_emit_poc',
    'examples.solutions.data_platform.governance.data_map_hot_path_health_poc',
    'examples.solutions.data_platform.governance.data_map_quality_lineage_poc',
    # Data Platform - Ingestion
    'examples.solutions.data_platform.ingestion.db_object_store_poc',
    'examples.solutions.data_platform.ingestion.dolphindb_to_memmap_poc',
    'examples.solutions.data_platform.ingestion.memmap_poc',
    'examples.solutions.data_platform.ingestion.object_store_ingestion_poc',
    'examples.solutions.data_platform.ingestion.rdbms_poc',
    'examples.solutions.data_platform.ingestion.redis_snapshot_poc',
    # Data Platform - Scenarios
    'examples.solutions.data_platform.scenarios.a_share_fundamental_pit_poc',
    'examples.solutions.data_platform.scenarios.a_share_minute_poc',
    'examples.solutions.data_platform.scenarios.a_share_tick_snapshot_poc',
    # Data Platform - Stages
    'examples.solutions.data_platform.stages.stage1_monitoring_poc',
    'examples.solutions.data_platform.stages.stage2_governance_poc',
    'examples.solutions.data_platform.stages.stage3_streaming_poc',
    'examples.solutions.data_platform.stages.stage4_compliance_cost_poc',
    'examples.solutions.data_platform.stages.stage5_feature_store_poc',
]

# ============================================================================
# Test Functions
# ============================================================================


def run_example(module_name: str) -> Tuple[bool, float, str]:
    """Run a single example with main() and return success, duration, error."""
    start = time.time()
    try:
        import io

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()

        module = importlib.import_module(module_name)
        if hasattr(module, 'main'):
            module.main()

        sys.stdout = old_stdout
        duration = time.time() - start
        return True, duration, ''
    except Exception as e:
        sys.stdout = old_stdout
        duration = time.time() - start
        return False, duration, str(e)[:100]


def import_example(module_name: str) -> Tuple[bool, float, str]:
    """Import an example module and return success, duration, error."""
    start = time.time()
    try:
        importlib.import_module(module_name)
        duration = time.time() - start
        return True, duration, ''
    except Exception as e:
        duration = time.time() - start
        return False, duration, str(e)[:100]


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run all examples."""
    print('=' * 80)
    print('di-effect Complete Examples Test Runner')
    print('=' * 80)
    print()

    all_passed = True
    total_time = 0.0

    # Test runnable examples
    print(f'Testing {len(RUNNABLE_EXAMPLES)} runnable examples...')
    print()
    runnable_results = []
    for i, module_name in enumerate(RUNNABLE_EXAMPLES, 1):
        short_name = module_name.replace('examples.', '')
        print(f'[{i:2d}/{len(RUNNABLE_EXAMPLES)}] {short_name}...', end=' ', flush=True)

        success, duration, error = run_example(module_name)
        runnable_results.append((short_name, success, duration, error))
        total_time += duration

        if success:
            print(f'[OK] ({duration:.2f}s)')
        else:
            print(f'[FAIL] ({duration:.2f}s)')
            if error:
                print(f'      {error}')
            all_passed = False

    print()

    # Test importable examples
    print(f'Testing {len(IMPORTABLE_EXAMPLES)} importable examples (PoC)...')
    print()
    importable_results = []
    for i, module_name in enumerate(IMPORTABLE_EXAMPLES, 1):
        short_name = module_name.replace('examples.', '')
        print(f'[{i:2d}/{len(IMPORTABLE_EXAMPLES)}] {short_name}...', end=' ', flush=True)

        success, duration, error = import_example(module_name)
        importable_results.append((short_name, success, duration, error))
        total_time += duration

        if success:
            print(f'[OK] ({duration:.3f}s)')
        else:
            print(f'[FAIL] ({duration:.3f}s)')
            if error:
                print(f'      {error}')
            all_passed = False

    # Summary
    print()
    print('=' * 80)
    print('Test Summary')
    print('=' * 80)

    runnable_passed = sum(1 for _, success, _, _ in runnable_results if success)
    importable_passed = sum(1 for _, success, _, _ in importable_results if success)
    total = len(RUNNABLE_EXAMPLES) + len(IMPORTABLE_EXAMPLES)
    passed = runnable_passed + importable_passed

    print(f'Runnable:    {runnable_passed}/{len(RUNNABLE_EXAMPLES)} passed')
    print(f'Importable:  {importable_passed}/{len(IMPORTABLE_EXAMPLES)} passed')
    print(f'Total:       {passed}/{total} passed')
    print(f'Time:        {total_time:.2f}s')
    print()

    if not all_passed:
        print('Failed examples:')
        for name, success, _, error in runnable_results + importable_results:
            if not success:
                print(f'  - {name}')
                if error:
                    print(f'    {error}')
        print()
        sys.exit(1)
    else:
        print(f'All {total} examples passed! [OK]')
        sys.exit(0)


if __name__ == '__main__':
    main()
