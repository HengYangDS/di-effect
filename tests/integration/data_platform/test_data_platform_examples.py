"""Smoke tests for data platform examples."""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache

import pytest

from tests._allure import attach_json
from tests._allure import attach_markdown
from tests._allure import epic
from tests._allure import feature
from tests._allure import severity
from tests._allure import step
from tests._allure import story

EXAMPLES_REASON = 'data platform examples are not available'


def _import_module(path: str):
    return pytest.importorskip(path, reason=EXAMPLES_REASON)


@lru_cache(maxsize=1)
def _load_builders():
    return {
        'build_binlog_cdc_payload': _import_module(
            'examples.data_platform.cdc.binlog_cdc_pit_poc',
        ).build_binlog_cdc_payload,
        'build_cdc_pit_payload': _import_module(
            'examples.data_platform.cdc.cdc_pit_poc',
        ).build_cdc_pit_payload,
        'build_multi_sink_payload': _import_module(
            'examples.data_platform.fusion.multi_sink_poc',
        ).build_multi_sink_payload,
        'build_multi_source_payload': _import_module(
            'examples.data_platform.fusion.multi_source_fusion_poc',
        ).build_multi_source_payload,
        'build_multi_source_pit_payload': _import_module(
            'examples.data_platform.fusion.multi_source_pit_poc',
        ).build_multi_source_pit_payload,
        'build_hot_path_health_payload': _import_module(
            'examples.data_platform.governance.data_map_hot_path_health_poc',
        ).build_hot_path_health_payload,
        'build_db_object_store_payload': _import_module(
            'examples.data_platform.ingestion.db_object_store_poc',
        ).build_db_object_store_payload,
        'build_dolphindb_memmap_payload': _import_module(
            'examples.data_platform.ingestion.dolphindb_to_memmap_poc',
        ).build_dolphindb_memmap_payload,
        'build_memmap_payload': _import_module(
            'examples.data_platform.ingestion.memmap_poc',
        ).build_memmap_payload,
        'build_object_store_payload': _import_module(
            'examples.data_platform.ingestion.object_store_ingestion_poc',
        ).build_object_store_payload,
        'build_rdbms_payload': _import_module(
            'examples.data_platform.ingestion.rdbms_poc',
        ).build_rdbms_payload,
        'build_redis_snapshot_payload': _import_module(
            'examples.data_platform.ingestion.redis_snapshot_poc',
        ).build_redis_snapshot_payload,
        'build_a_share_fundamental_payload': _import_module(
            'examples.data_platform.scenarios.a_share_fundamental_pit_poc',
        ).build_a_share_fundamental_payload,
        'build_a_share_minute_payload': _import_module(
            'examples.data_platform.scenarios.a_share_minute_poc',
        ).build_a_share_minute_payload,
        'build_a_share_tick_snapshot_payload': _import_module(
            'examples.data_platform.scenarios.a_share_tick_snapshot_poc',
        ).build_a_share_tick_snapshot_payload,
        'build_stage1_monitoring_payload_summary': _import_module(
            'examples.data_platform.stages.stage1_monitoring_poc',
        ).build_stage1_monitoring_payload_summary,
        'build_stage2_governance_payload_summary': _import_module(
            'examples.data_platform.stages.stage2_governance_poc',
        ).build_stage2_governance_payload_summary,
        'build_stage3_streaming_payload_summary': _import_module(
            'examples.data_platform.stages.stage3_streaming_poc',
        ).build_stage3_streaming_payload_summary,
        'build_stage4_compliance_payload_summary': _import_module(
            'examples.data_platform.stages.stage4_compliance_cost_poc',
        ).build_stage4_compliance_payload_summary,
        'build_stage5_feature_store_payload_summary': _import_module(
            'examples.data_platform.stages.stage5_feature_store_poc',
        ).build_stage5_feature_store_payload_summary,
    }


def _builder(name: str):
    return _load_builders()[name]


def build_binlog_cdc_payload():
    return _builder('build_binlog_cdc_payload')()


def build_cdc_pit_payload():
    return _builder('build_cdc_pit_payload')()


def build_multi_sink_payload():
    return _builder('build_multi_sink_payload')()


def build_multi_source_payload():
    return _builder('build_multi_source_payload')()


def build_multi_source_pit_payload():
    return _builder('build_multi_source_pit_payload')()


def build_hot_path_health_payload():
    return _builder('build_hot_path_health_payload')()


def build_db_object_store_payload():
    return _builder('build_db_object_store_payload')()


def build_dolphindb_memmap_payload():
    return _builder('build_dolphindb_memmap_payload')()


def build_memmap_payload():
    return _builder('build_memmap_payload')()


def build_object_store_payload():
    return _builder('build_object_store_payload')()


def build_rdbms_payload():
    return _builder('build_rdbms_payload')()


def build_redis_snapshot_payload():
    return _builder('build_redis_snapshot_payload')()


def build_a_share_fundamental_payload():
    return _builder('build_a_share_fundamental_payload')()


def build_a_share_minute_payload():
    return _builder('build_a_share_minute_payload')()


def build_a_share_tick_snapshot_payload():
    return _builder('build_a_share_tick_snapshot_payload')()


def build_stage1_monitoring_payload_summary():
    return _builder('build_stage1_monitoring_payload_summary')()


def build_stage2_governance_payload_summary():
    return _builder('build_stage2_governance_payload_summary')()


def build_stage3_streaming_payload_summary():
    return _builder('build_stage3_streaming_payload_summary')()


def build_stage4_compliance_payload_summary():
    return _builder('build_stage4_compliance_payload_summary')()


def build_stage5_feature_store_payload_summary():
    return _builder('build_stage5_feature_store_payload_summary')()


# ============================================================================
# Helpers
# ============================================================================

pytestmark = pytest.mark.integration


def _data_platform_labels(func):
    """Return data platform labels."""
    return epic('quant-platform')(feature('data-platform')(func))


# ============================================================================
# Tests
# ============================================================================


@_data_platform_labels
@story('multi-sink')
def test_multi_sink_example():
    payload = build_multi_sink_payload()
    assert payload['name'] == 'a_share_daily_multi_sink'
    assert ('transform_bars', 'load_csv') in payload['edges']
    assert ('transform_bars', 'load_json') in payload['edges']
    assert payload['rows_in'] == 2
    assert payload['rows_out']['load_csv'] == 2
    assert payload['rows_out']['load_json'] == 2
    assert payload['sinks_written']['csv'] is True
    assert payload['sinks_written']['json'] is True
    assert 'transform_bars --> load_csv' in payload['mermaid']


@_data_platform_labels
@story('db-object-store')
def test_db_object_store_example():
    payload = build_db_object_store_payload()
    object_to_db = payload['object_to_db']
    db_to_object = payload['db_to_object']
    assert object_to_db['name'] == 'a_share_fundamentals_object_store_to_db'
    assert object_to_db['rows_in'] == 2
    assert object_to_db['rows_out'] == 2
    assert object_to_db['db_written'] is True
    assert 'extract_fundamentals --> parse_fundamentals' in object_to_db['mermaid']
    assert db_to_object['name'] == 'a_share_fundamentals_db_to_object_store'
    assert db_to_object['rows_in'] == 2
    assert db_to_object['rows_out'] == 2
    assert db_to_object['object_written'] is True
    assert 'extract_db --> prepare_export' in db_to_object['mermaid']


@_data_platform_labels
@story('object-store-ingestion')
def test_object_store_ingestion_example():
    payload = build_object_store_payload()
    assert payload['name'] == 'a_share_object_store_ingestion'
    assert payload['rows_in'] == 2
    assert payload['rows_out']['load_oss'] == 2
    assert payload['rows_out']['load_ftp'] == 2
    assert payload['sinks_written']['oss'] is True
    assert payload['sinks_written']['ftp'] is True
    assert 'extract_bars --> parse_bars' in payload['mermaid']


@_data_platform_labels
@story('redis-snapshot')
def test_redis_snapshot_example():
    payload = build_redis_snapshot_payload()
    assert payload['name'] == 'a_share_positions_redis_snapshot'
    assert payload['rows_out'] == 1
    assert payload['sink_written'] is True
    assert 'positions:600000.SH' in payload['snapshot_keys']
    assert 'positions:meta' in payload['snapshot_keys']
    assert 'extract_redis --> load_snapshot' in payload['mermaid']


@_data_platform_labels
@story('rdbms-poc')
def test_rdbms_poc_example():
    payload = build_rdbms_payload()
    assert payload['name'] == 'a_share_rdbms_to_ddb_csv'
    assert ('transform_bars', 'load_ddb') in payload['edges']
    assert ('transform_bars', 'load_csv') in payload['edges']
    assert payload['rows_in'] == 2
    assert payload['rows_out']['load_ddb'] == 2
    assert payload['rows_out']['load_csv'] == 2
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['csv'] is True
    assert 'transform_bars --> load_ddb' in payload['mermaid']


@_data_platform_labels
@story('a-share-fundamental-pit')
@severity('critical')
def test_a_share_fundamental_pit_example():
    with step('build a-share fundamental PIT payload'):
        payload = build_a_share_fundamental_payload()
    attach_json('payload', payload)
    attach_markdown('mermaid', payload['mermaid'])
    attach_json('quality_reports', payload['quality_reports'])
    attach_json('data_map', payload['data_map'])
    attach_json('openlineage', payload['openlineage_event'])
    attach_json('audit_event', payload['audit_event'])
    assert payload['name'] == 'a_share_fundamental_pit'
    assert payload['rows_in'] == 6
    assert payload['pit_rows'] == 4
    assert payload['factor_rows'] == 6
    assert payload['signal_rows'] >= 1
    assert payload['orders_rows'] >= 1
    assert payload['quality_reports']['prices']['ok'] is True
    assert payload['quality_reports']['factors']['ok'] is True
    assert payload['sinks_written']['factor_csv'] is True
    assert payload['sinks_written']['factor_ddb'] is True
    assert payload['sinks_written']['orders_csv'] is True
    assert payload['sinks_written']['pnl_json'] is True
    assert 'extract_income --> merge_fundamentals' in payload['mermaid']


@_data_platform_labels
@story('a-share-minute')
@severity('normal')
def test_a_share_minute_example():
    with step('build minute bar features payload'):
        payload = build_a_share_minute_payload()
    attach_json('payload', payload)
    attach_markdown('mermaid', payload['mermaid'])
    assert payload['name'] == 'a_share_minute_features'
    assert payload['rows_in'] == 4
    assert payload['feature_rows'] == 2
    assert payload['sinks_written']['features_csv'] is True
    assert 'extract_minute_bars --> compute_minute_features' in payload['mermaid']


@_data_platform_labels
@story('a-share-tick-snapshot')
@severity('minor')
def test_a_share_tick_snapshot_example():
    with step('build tick/snapshot microstructure payload'):
        payload = build_a_share_tick_snapshot_payload()
    attach_json('payload', payload)
    attach_markdown('mermaid', payload['mermaid'])
    assert payload['name'] == 'a_share_tick_snapshot'
    assert payload['rows_in'] == 3
    assert payload['feature_rows'] == 3
    assert payload['sinks_written']['micro_features_csv'] is True
    assert 'extract_ticks --> compute_micro_features' in payload['mermaid']


@_data_platform_labels
@story('memmap-poc')
@pytest.mark.requires_optional('numpy')
def test_memmap_poc_example():
    payload = build_memmap_payload()
    assert payload['name'] == 'a_share_factor_memmap'
    assert payload['rows_in'] == 4
    assert payload['rows_out'] == 4
    assert payload['shape'] == (4, 3)
    assert payload['dtype'] == 'float32'
    assert payload['output_sum'] == pytest.approx(payload['input_sum'] * 2.0)
    assert 'extract_memmap --> scale_array' in payload['mermaid']


@_data_platform_labels
@story('dolphindb-memmap')
@pytest.mark.requires_optional('numpy')
def test_dolphindb_memmap_poc_example():
    payload = build_dolphindb_memmap_payload()
    assert payload['name'] == 'a_share_ddb_to_memmap_dir'
    assert payload['rows_in'] == 6
    assert payload['rows_out'] == 6
    assert payload['layout'] == 'dir'
    assert payload['files'] == ('part-0000.dat', 'part-0001.dat', 'part-0002.dat')
    assert payload['manifest']['layout'] == 'dir'
    assert payload['manifest']['files'] == list(payload['files'])
    assert payload['manifest']['shard_rows'] == 2
    assert payload['manifest']['rows_total'] == 6
    assert payload['output_sum'] == pytest.approx(payload['input_sum'] * 2.0)
    assert 'extract_ddb --> scale_factors' in payload['mermaid']


@_data_platform_labels
@story('multi-source-fusion')
def test_multi_source_fusion_example():
    payload = build_multi_source_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'a_share_daily_multi_source_fusion'
    assert ('merge_bars', 'load_ddb') in payload['edges']
    assert ('merge_bars', 'load_csv') in payload['edges']
    assert payload['rows_in']['rdbms'] == 2
    assert payload['rows_in']['csv'] == 2
    assert payload['rows_fused'] == 3
    assert payload['rows_out']['load_ddb'] == 3
    assert payload['rows_out']['load_csv'] == 3
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['csv'] is True
    assert isinstance(payload['faker_used'], bool)
    assert 'merge_bars --> load_ddb' in payload['mermaid']


@_data_platform_labels
@story('multi-source-pit')
def test_multi_source_pit_example():
    payload = build_multi_source_pit_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'a_share_daily_multi_source_pit'
    assert payload['rows_in']['rdbms'] == 2
    assert payload['rows_in']['csv'] == 2
    assert payload['cdc_events'] == 4
    assert payload['zipper_rows'] == 4
    assert payload['rows_out']['load_zipper'] == 4
    assert payload['rows_out']['load_checkpoint'] == 1
    assert payload['rows_out']['load_metrics'] == 1
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['checkpoint'] is True
    assert payload['sinks_written']['metrics'] is True
    metrics = payload['metrics']
    assert metrics['unique_keys'] == 3
    assert metrics['overlap_keys'] == 1
    assert metrics['latest_source']['rdbms'] == 1
    assert metrics['latest_source']['csv'] == 2
    assert 'normalize_events --> select_events' in payload['mermaid']


@_data_platform_labels
@story('cdc-pit')
def test_cdc_pit_poc_example():
    payload = build_cdc_pit_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'a_share_daily_cdc_pit'
    assert payload['rows_in'] == 4
    assert payload['zipper_rows'] == 4
    assert payload['rows_out']['load_zipper'] == 4
    assert payload['rows_out']['load_checkpoint'] == 1
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['checkpoint'] is True
    assert 'merge_zipper --> select_zipper' in payload['mermaid']


@_data_platform_labels
@story('binlog-cdc')
def test_binlog_cdc_pit_example():
    payload = build_binlog_cdc_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'a_share_binlog_cdc_pit'
    assert payload['rows_in'] == 6
    assert payload['zipper_rows']['daily_bars'] == 4
    assert payload['zipper_rows']['fundamentals'] == 2
    metrics = payload['metrics']
    bars_checkpoint = payload['checkpoints']['daily_bars']
    fundamentals_checkpoint = payload['checkpoints']['fundamentals']
    stream_checkpoint = payload['checkpoints']['stream']
    checkpoint_consistency = payload['checkpoint_consistency']
    attach_json('metrics', metrics)
    attach_json('checkpoint_daily_bars', bars_checkpoint)
    attach_json('checkpoint_fundamentals', fundamentals_checkpoint)
    attach_json('checkpoint_stream', stream_checkpoint)
    attach_json('checkpoint_consistency', checkpoint_consistency)
    assert metrics['events_total'] == 6
    assert metrics['ops']['c'] == 3
    assert metrics['ops']['u'] == 2
    assert metrics['ops']['d'] == 1
    assert metrics['tables']['daily_bars'] == 4
    assert metrics['tables']['fundamentals'] == 2
    assert metrics['lag_seconds']['min'] == 1
    assert metrics['lag_seconds']['max'] == 1
    assert metrics['binlog']['files']['mysql-bin.000001'] == 4
    assert metrics['binlog']['files']['mysql-bin.000002'] == 2
    assert metrics['source_seq']['monotonic'] is True
    assert bars_checkpoint['last_source_seq'] == metrics['source_seq']['max']
    assert bars_checkpoint['last_source_ts'] == '2026-01-02T10:10:00'
    assert bars_checkpoint['last_binlog_file'] == 'mysql-bin.000002'
    assert bars_checkpoint['last_log_pos'] == 80
    assert bars_checkpoint['last_gtid'] == 'uuid:4'
    assert fundamentals_checkpoint['last_source_ts'] == '2026-01-02T10:05:00'
    assert fundamentals_checkpoint['last_binlog_file'] == 'mysql-bin.000002'
    assert fundamentals_checkpoint['last_log_pos'] == 70
    assert fundamentals_checkpoint['last_gtid'] == 'uuid:3-1'
    assert stream_checkpoint['last_source_ts'] == '2026-01-02T10:10:00'
    assert stream_checkpoint['last_binlog_file'] == 'mysql-bin.000002'
    assert stream_checkpoint['last_log_pos'] == 80
    assert checkpoint_consistency['stream_ge_bars'] is True
    assert checkpoint_consistency['stream_ge_fundamentals'] is True
    assert checkpoint_consistency['stream_eq_max_table'] is True
    assert payload['rows_out']['load_daily_bars_zipper'] == 4
    assert payload['rows_out']['load_fundamentals_zipper'] == 2
    assert payload['rows_out']['load_daily_bars_checkpoint'] == 1
    assert payload['rows_out']['load_fundamentals_checkpoint'] == 1
    assert payload['rows_out']['load_stream_checkpoint'] == 1
    assert payload['rows_out']['load_metrics'] == 1
    assert payload['sinks_written']['daily_bars_zipper'] is True
    assert payload['sinks_written']['fundamentals_zipper'] is True
    assert payload['sinks_written']['daily_bars_checkpoint'] is True
    assert payload['sinks_written']['fundamentals_checkpoint'] is True
    assert payload['sinks_written']['stream_checkpoint'] is True
    assert payload['sinks_written']['metrics'] is True
    assert 'extract_binlog --> route_events' in payload['mermaid']


@_data_platform_labels
@story('stage1-monitoring')
def test_stage1_monitoring_example():
    payload = build_stage1_monitoring_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage1'
    assert payload['zipper_rows'] == 4
    assert payload['checkpoint']['last_source_seq'] == 4
    assert payload['monitoring']['run.failure_rate'] == 0.1


@_data_platform_labels
@story('stage2-governance')
def test_stage2_governance_example():
    payload = build_stage2_governance_payload_summary()
    attach_json('payload', payload)
    attach_json('bi_contract', payload['bi_contract'])
    attach_json('data_api_contract', payload['data_api_contract'])
    attach_json('data_map_view', payload['data_map_view'])
    attach_json('datahub_payloads', payload['datahub_payloads'])
    assert payload['stage'] == 'stage2'
    assert payload['catalog_entries'] == payload['datasets']
    assert payload['lineage_edges'] >= 1
    contract = payload['bi_contract']
    assert contract['model'] == 'a_share_factor_mart'
    assert contract['workspace'] == 'quant-research'
    assert 'ret' in contract['metrics']
    api_contract = payload['data_api_contract']
    assert api_contract['name'] == 'a_share_factor_mart'
    assert api_contract['schema_name'] == 'a_share_factor_mart'
    assert api_contract['sla_max_duration_s'] == 2
    assert api_contract['freshness_sla_s'] == 300
    assert payload['data_map_index_size'] == payload['datasets']
    assert payload['data_map_search_count'] == payload['gold_datasets']
    assert len(payload['data_map_view']['datasets']) >= 1
    assert payload['datahub_payloads'][0]['platform'] == 'dolphindb'


@_data_platform_labels
@story('data-map-hot-path-health')
def test_data_map_hot_path_health_example():
    payload = build_hot_path_health_payload()
    attach_json('payload', payload)
    snapshot = payload['data_map_snapshot']
    datasets = snapshot['datasets']
    assert payload['name'] == 'hot_path_health_snapshot'
    assert payload['datasets'] == 4
    target = None
    for dataset in datasets:
        if dataset.get('id') == 'ds://market/minute_rt':
            target = dataset
            break
    assert target is not None
    assert target['health_score'] == 92
    assert target['health_status'] == 'green'
    assert target['backlog_limit_rows'] == 100000


@_data_platform_labels
@story('stage3-streaming')
def test_stage3_streaming_example():
    payload = build_stage3_streaming_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage3'
    assert payload['parity'] is True
    assert payload['zipper_rows'] == 4
    assert isinstance(payload['streaming_used'], bool)
    assert payload['trigger']['trigger.source'] == 'kafka'
    step_meta = payload['step_metadata']
    assert step_meta['checkpoint.store.type'] == 'redis'
    assert step_meta['checkpoint.store.uri'] == 'redis://localhost:6379/0'
    monitoring = payload['monitoring']
    assert monitoring['stream.batch_size'] >= 0
    assert monitoring['stream.batch_capacity'] >= 1
    assert monitoring['stream.backpressure_ratio'] >= 0.0


@_data_platform_labels
@story('stage4-compliance')
def test_stage4_compliance_example():
    payload = build_stage4_compliance_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage4'
    assert payload['access']['analyst'] is False
    assert payload['access']['platform'] is True
    assert payload['cost']['status'] in ('ok', 'warn', 'throttle', 'freeze')
    events = payload['audit_events']
    assert len(events) == 4
    assert events[0]['action'] == 'access.check'
    assert events[-1]['action'] == 'cost.budget'


@_data_platform_labels
@story('stage5-feature-store')
def test_stage5_feature_store_example():
    payload = build_stage5_feature_store_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage5'
    assert payload['training_rows'] == 3
    assert payload['feature_rows'] == 3
    assert payload['online_rows'] >= 1
    assert payload['training_dataset_rows'] == 3
    assert payload['quality_report']['ok'] is True
    assert payload['catalog_entries'] >= 1
    assert payload['lineage_edges'] >= 1
