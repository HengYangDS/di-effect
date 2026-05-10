"""Examples index smoke tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

# ============================================================================
# Tests
# ============================================================================


def test_examples_readme_lists_files() -> None:
    root = repository_root()
    examples_dir = root / 'examples'
    readme_path = examples_dir / 'README.md'

    assert readme_path.exists()
    readme = readme_path.read_text(encoding='utf-8')

    assert readme.strip().startswith('# di-effect Examples')

    example_files = [
        # Foundations (13 files - added injector_providers.py)
        Path('foundations') / 'dependency_injection' / 'injector_basics.py',
        Path('foundations') / 'dependency_injection' / 'injector_dependencies.py',
        Path('foundations') / 'dependency_injection' / 'injector_scopes.py',
        Path('foundations') / 'dependency_injection' / 'injector_async.py',
        Path('foundations') / 'dependency_injection' / 'injector_providers.py',
        Path('foundations') / 'results' / 'result_basics.py',
        Path('foundations') / 'results' / 'result_patterns.py',
        Path('foundations') / 'effects' / 'effect_basics.py',
        Path('foundations') / 'effects' / 'effect_patterns.py',
        Path('foundations') / 'effects' / 'computation_basics.py',
        Path('foundations') / 'advanced' / 'markers.py',
        Path('foundations') / 'advanced' / 'lazy_dependencies.py',
        Path('foundations') / 'advanced' / 'factory.py',
        # DSL and Pipelines (4 files - added 3 new)
        Path('dsl_and_pipelines') / 'pipeline_hello_world.py',
        Path('dsl_and_pipelines') / 'pipeline_steps.py',
        Path('dsl_and_pipelines') / 'spec_plan_runner.py',
        Path('dsl_and_pipelines') / 'pipeline.py',
        # Data Ingestion (3 core files)
        Path('data_ingestion') / 'connectors' / 'database.py',
        Path('data_ingestion') / 'connectors' / 'dataframe.py',
        Path('data_ingestion') / 'connectors' / 'rdbms.py',
        # Orchestration
        Path('orchestration') / 'factor_scheduler.py',
        # CDC and PIT (2 files)
        Path('cdc_and_pit') / 'cdc_to_pit.py',
        Path('cdc_and_pit') / 'binlog_realtime.py',
        # Quant Scenarios (1 core file)
        Path('quant_scenarios') / 'daily_factor_pipeline.py',
    ]

    for relpath in example_files:
        assert (examples_dir / relpath).exists()
