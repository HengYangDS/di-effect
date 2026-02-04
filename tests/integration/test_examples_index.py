"""Examples index smoke tests."""

import os

import pytest


@pytest.mark.integration
def test_examples_readme_lists_files():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    examples_dir = os.path.join(root, 'examples')
    readme_path = os.path.join(examples_dir, 'README.md')

    assert os.path.exists(readme_path)
    with open(readme_path, encoding='utf-8') as handle:
        readme = handle.read()

    root_examples = (
        'orchestration_minimal.py',
        'pipeline_mermaid.py',
        'dataframe_io_basic.py',
        'connectors_basic.py',
        'web_service_wsgi.py',
    )
    data_platform_examples = (
        'multi_sink_poc.py',
        'db_object_store_poc.py',
        'rdbms_poc.py',
        'memmap_poc.py',
        'multi_source_fusion_poc.py',
        'multi_source_pit_poc.py',
        'cdc_pit_poc.py',
        'binlog_cdc_pit_poc.py',
        'stage1_monitoring_poc.py',
        'stage2_governance_poc.py',
        'stage3_streaming_poc.py',
        'stage4_compliance_cost_poc.py',
        'a_share_fundamental_pit_poc.py',
        'a_share_minute_poc.py',
        'a_share_tick_snapshot_poc.py',
        'quant_daily_e2e.py',
    )

    for name in root_examples:
        assert name in readme
        assert os.path.exists(os.path.join(examples_dir, name))

    for name in data_platform_examples:
        assert name in readme
        assert os.path.exists(os.path.join(examples_dir, 'data_platform', name))
