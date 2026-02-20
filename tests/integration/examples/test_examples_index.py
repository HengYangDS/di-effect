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
        # Foundations (12 files)
        Path('foundations') / 'injector_basics.py',
        Path('foundations') / 'injector_dependencies.py',
        Path('foundations') / 'injector_scopes.py',
        Path('foundations') / 'injector_async.py',
        Path('foundations') / 'result_basics.py',
        Path('foundations') / 'result_patterns.py',
        Path('foundations') / 'effect_basics.py',
        Path('foundations') / 'effect_patterns.py',
        Path('foundations') / 'computation_basics.py',
        Path('foundations') / 'markers_advanced.py',
        Path('foundations') / 'lazy_dependencies.py',
        Path('foundations') / 'factory.py',
        # DSL and Pipelines (1 file)
        Path('dsl_and_pipelines') / 'pipeline.py',
        # Data Ingestion (3 core files)
        Path('data_ingestion') / 'database.py',
        Path('data_ingestion') / 'dataframe_io.py',
        Path('data_ingestion') / 'rdbms_poc.py',
        # Orchestration
        Path('orchestration') / 'web_flask.py',
        # CDC and PIT (2 files)
        Path('cdc_and_pit') / 'cdc_pit_poc.py',
        Path('cdc_and_pit') / 'binlog_cdc_pit_poc.py',
        # Quant Scenarios (1 core file)
        Path('quant_scenarios') / 'quant_daily_e2e.py',
    ]

    for relpath in example_files:
        assert (examples_dir / relpath).exists()
