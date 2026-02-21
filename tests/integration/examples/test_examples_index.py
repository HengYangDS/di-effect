"""Examples index smoke tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

# ============================================================================
# Helpers
# ============================================================================

pytestmark = pytest.mark.integration

# ============================================================================
# Tests
# ============================================================================


def test_examples_readme_lists_files():
    root = Path(__file__).resolve().parents[3]
    examples_dir = root / 'examples'
    readme_path = examples_dir / 'README.md'

    assert readme_path.exists()
    readme = readme_path.read_text(encoding='utf-8')

    assert readme.strip().startswith('# di-effect Examples')

    example_files = [
        # Foundations (13 files - added injector_providers.py)
        Path('foundations') / 'injector_basics.py',
        Path('foundations') / 'injector_dependencies.py',
        Path('foundations') / 'injector_scopes.py',
        Path('foundations') / 'injector_async.py',
        Path('foundations') / 'injector_providers.py',
        Path('foundations') / 'result_basics.py',
        Path('foundations') / 'result_patterns.py',
        Path('foundations') / 'effect_basics.py',
        Path('foundations') / 'effect_patterns.py',
        Path('foundations') / 'computation_basics.py',
        Path('foundations') / 'markers_advanced.py',
        Path('foundations') / 'lazy_dependencies.py',
        Path('foundations') / 'factory.py',
        # DSL and Pipelines (4 files - added 3 new)
        Path('dsl_and_pipelines') / 'pipeline_hello_world.py',
        Path('dsl_and_pipelines') / 'pipeline_steps.py',
        Path('dsl_and_pipelines') / 'spec_plan_runner.py',
        Path('dsl_and_pipelines') / 'pipeline.py',
        # Data Ingestion (3 core files)
        Path('data_ingestion') / 'database.py',
        Path('data_ingestion') / 'dataframe_io.py',
        Path('data_ingestion') / 'rdbms_connector.py',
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
