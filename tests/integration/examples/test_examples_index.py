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

    root_examples = {
        'basic_di.py': Path('core') / 'basic_di.py',
        'async_di.py': Path('core') / 'async_di.py',
        'orchestration_minimal.py': Path('orchestration') / 'orchestration_minimal.py',
        'pipeline_mermaid.py': Path('pipeline') / 'pipeline_mermaid.py',
        'dataframe_io_basic.py': Path('io') / 'dataframe_io_basic.py',
        'connectors_basic.py': Path('connectors') / 'connectors_basic.py',
        'web_service_wsgi.py': Path('web') / 'web_service_wsgi.py',
    }
    data_platform_examples = {
        'multi_sink_poc.py': Path('data_platform') / 'fusion' / 'multi_sink_poc.py',
        'db_object_store_poc.py': Path('data_platform') / 'ingestion' / 'db_object_store_poc.py',
        'rdbms_poc.py': Path('data_platform') / 'ingestion' / 'rdbms_poc.py',
        'memmap_poc.py': Path('data_platform') / 'ingestion' / 'memmap_poc.py',
        'multi_source_fusion_poc.py': Path('data_platform')
        / 'fusion'
        / 'multi_source_fusion_poc.py',
        'multi_source_pit_poc.py': Path('data_platform') / 'fusion' / 'multi_source_pit_poc.py',
        'cdc_pit_poc.py': Path('data_platform') / 'cdc' / 'cdc_pit_poc.py',
        'binlog_cdc_pit_poc.py': Path('data_platform') / 'cdc' / 'binlog_cdc_pit_poc.py',
        'stage1_monitoring_poc.py': Path('data_platform') / 'stages' / 'stage1_monitoring_poc.py',
        'stage2_governance_poc.py': Path('data_platform') / 'stages' / 'stage2_governance_poc.py',
        'stage3_streaming_poc.py': Path('data_platform') / 'stages' / 'stage3_streaming_poc.py',
        'stage4_compliance_cost_poc.py': Path('data_platform')
        / 'stages'
        / 'stage4_compliance_cost_poc.py',
        'a_share_fundamental_pit_poc.py': Path('data_platform')
        / 'scenarios'
        / 'a_share_fundamental_pit_poc.py',
        'a_share_minute_poc.py': Path('data_platform') / 'scenarios' / 'a_share_minute_poc.py',
        'a_share_tick_snapshot_poc.py': Path('data_platform')
        / 'scenarios'
        / 'a_share_tick_snapshot_poc.py',
        'quant_daily_e2e.py': Path('data_platform') / 'e2e' / 'quant_daily_e2e.py',
    }

    for name, relpath in root_examples.items():
        assert name in readme
        assert (examples_dir / relpath).exists()

    for name, relpath in data_platform_examples.items():
        assert name in readme
        assert (examples_dir / relpath).exists()
