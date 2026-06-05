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
        # Core contracts.
        Path('core') / 'dependency_injection' / 'injector_basics.py',
        Path('core') / 'dependency_injection' / 'injector_dependencies.py',
        Path('core') / 'dependency_injection' / 'injector_scopes.py',
        Path('core') / 'dependency_injection' / 'injector_async.py',
        Path('core') / 'dependency_injection' / 'injector_providers.py',
        Path('core') / 'results' / 'result_basics.py',
        Path('core') / 'results' / 'result_patterns.py',
        Path('core') / 'effects' / 'effect_basics.py',
        Path('core') / 'effects' / 'effect_patterns.py',
        Path('core') / 'effects' / 'computation_basics.py',
        Path('core') / 'advanced' / 'markers.py',
        Path('core') / 'advanced' / 'lazy_dependencies.py',
        Path('core') / 'advanced' / 'factory.py',
        # Pipeline DSL.
        Path('pipeline_dsl') / 'pipeline_hello_world.py',
        Path('pipeline_dsl') / 'pipeline_steps.py',
        Path('pipeline_dsl') / 'spec_plan_runner.py',
        Path('pipeline_dsl') / 'pipeline.py',
        # Data platform.
        Path('data_platform') / 'ingestion' / 'connectors' / 'database.py',
        Path('data_platform') / 'ingestion' / 'connectors' / 'dataframe.py',
        Path('data_platform') / 'ingestion' / 'connectors' / 'rdbms.py',
        Path('data_platform') / 'orchestration' / 'factor_scheduler.py',
        Path('data_platform') / 'cdc_pit' / 'cdc_to_pit.py',
        Path('data_platform') / 'cdc_pit' / 'binlog_realtime.py',
        Path('data_platform') / 'quant' / 'daily_factor_pipeline.py',
    ]

    for relpath in example_files:
        assert (examples_dir / relpath).exists()
