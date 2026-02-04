"""Smoke tests for examples."""

import json
import os

import pytest

from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from examples.connectors_basic import build_connector_demo
from examples.dataframe_io_basic import build_dataframe_io_demo
from examples.data_platform.binlog_cdc_pit_poc import build_binlog_cdc_payload
from examples.data_platform.cdc_pit_poc import build_cdc_pit_payload
from examples.data_platform.db_object_store_poc import build_db_object_store_payload
from examples.data_platform.object_store_ingestion_poc import build_object_store_payload
from examples.data_platform.redis_snapshot_poc import build_redis_snapshot_payload
from examples.data_platform.memmap_poc import build_memmap_payload
from examples.data_platform.multi_sink_poc import build_multi_sink_payload
from examples.data_platform.multi_source_fusion_poc import build_multi_source_payload
from examples.data_platform.multi_source_pit_poc import build_multi_source_pit_payload
from examples.data_platform.quant_daily_e2e import build_quant_daily_e2e_payload
from examples.data_platform.rdbms_poc import build_rdbms_payload
from examples.data_platform.a_share_fundamental_pit_poc import build_a_share_fundamental_payload
from examples.data_platform.a_share_minute_poc import build_a_share_minute_payload
from examples.data_platform.a_share_tick_snapshot_poc import build_a_share_tick_snapshot_payload
from examples.data_platform.stage1_monitoring_poc import build_stage1_monitoring_payload_summary
from examples.data_platform.stage2_governance_poc import build_stage2_governance_payload_summary
from examples.data_platform.stage3_streaming_poc import build_stage3_streaming_payload_summary
from examples.data_platform.stage4_compliance_cost_poc import build_stage4_compliance_payload_summary
from examples.orchestration_minimal import build_export
from examples.orchestration_minimal import build_strict_issues
from examples.pipeline_mermaid import build_mermaid
from examples.web_service_wsgi import app as wsgi_app
from tests._allure import attach_json
from tests._allure import attach_csv
from tests._allure import attach_markdown
from tests._allure import epic
from tests._allure import feature
from tests._allure import severity
from tests._allure import step
from tests._allure import story


def _format_csv(rows):
    if not rows:
        return ''
    columns = list(rows[0].keys())
    lines = [','.join(columns)]
    for row in rows:
        values = [str(row.get(column, '')) for column in columns]
        lines.append(','.join(values))
    return '\n'.join(lines)


@pytest.mark.integration
@pytest.mark.legacy
def test_orchestration_minimal_export():
    payload = build_export()
    assert payload['name'] == 'etl'
    assert payload['order'] == ('extract', 'transform')
    assert payload['edges'] == (('extract', 'transform'),)


@pytest.mark.integration
@pytest.mark.legacy
def test_orchestration_minimal_strict_issues_returns_list():
    issues = build_strict_issues()
    assert isinstance(issues, list)


@pytest.mark.integration
@pytest.mark.legacy
def test_pipeline_mermaid_export():
    diagram = build_mermaid()
    assert diagram.splitlines()[0] == 'flowchart TD'
    assert 'extract --> transform' in diagram


@pytest.mark.integration
@pytest.mark.legacy
def test_dataframe_io_example():
    payload = build_dataframe_io_demo()
    assert payload['csv_read'][0] in ('pandas', 'polars')
    assert payload['csv_write'][0] in ('pandas', 'polars')
    assert payload['parquet_read'][0] in ('pandas', 'polars')
    assert payload['parquet_write'][0] in ('pandas', 'polars')
    assert payload['feather_read'][0] == 'arrow'
    assert payload['feather_write'][0] in ('pandas', 'polars')


@pytest.mark.integration
@pytest.mark.legacy
def test_connector_example():
    payload = build_connector_demo()
    assert payload['postgres'][0] == 'postgres'
    assert payload['mysql'][0] == 'mysql'
    assert payload['mssql'][0] == 'mssql'
    assert payload['redis'][0] == 'redis'
    assert payload['duckdb'][0] == 'duckdb'
    assert payload['kafka_consumer'].topics == ('events',)
    assert payload['kafka_producer'].kwargs['bootstrap_servers'] == 'localhost:9092'
    assert payload['rabbitmq'].params.url.startswith('amqp://')


@pytest.mark.integration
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


@pytest.mark.integration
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


@pytest.mark.integration
def test_object_store_ingestion_example():
    payload = build_object_store_payload()
    assert payload['name'] == 'a_share_object_store_ingestion'
    assert payload['rows_in'] == 2
    assert payload['rows_out']['load_oss'] == 2
    assert payload['rows_out']['load_ftp'] == 2
    assert payload['sinks_written']['oss'] is True
    assert payload['sinks_written']['ftp'] is True
    assert 'extract_bars --> parse_bars' in payload['mermaid']


@pytest.mark.integration
@pytest.mark.legacy
def test_redis_snapshot_example():
    payload = build_redis_snapshot_payload()
    assert payload['name'] == 'orders_redis_snapshot'
    assert payload['rows_out'] == 1
    assert payload['sink_written'] is True
    assert 'orders:1' in payload['snapshot_keys']
    assert 'orders:meta' in payload['snapshot_keys']
    assert 'extract_redis --> load_snapshot' in payload['mermaid']


@pytest.mark.integration
@pytest.mark.legacy
def test_rdbms_poc_example():
    payload = build_rdbms_payload()
    assert payload['name'] == 'orders_rdbms_to_ddb_csv'
    assert ('transform_orders', 'load_ddb') in payload['edges']
    assert ('transform_orders', 'load_csv') in payload['edges']
    assert payload['rows_in'] == 2
    assert payload['rows_out']['load_ddb'] == 2
    assert payload['rows_out']['load_csv'] == 2
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['csv'] is True
    assert 'transform_orders --> load_ddb' in payload['mermaid']


@epic('quant-platform')
@feature('data-platform')
@story('a-share-fundamental-pit')
@severity('critical')
@pytest.mark.integration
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


@epic('quant-platform')
@feature('data-platform')
@story('a-share-minute')
@severity('normal')
@pytest.mark.integration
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


@epic('quant-platform')
@feature('data-platform')
@story('a-share-tick-snapshot')
@severity('minor')
@pytest.mark.integration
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


@pytest.mark.integration
@pytest.mark.legacy
@pytest.mark.requires_optional('numpy')
def test_memmap_poc_example():
    payload = build_memmap_payload()
    assert payload['name'] == 'memmap_etl'
    assert payload['rows_in'] == 4
    assert payload['rows_out'] == 4
    assert payload['shape'] == (4, 3)
    assert payload['dtype'] == 'float32'
    assert payload['output_sum'] == pytest.approx(payload['input_sum'] * 2.0)
    assert 'extract_memmap --> scale_array' in payload['mermaid']


@feature('data-platform')
@story('multi-source-fusion')
@pytest.mark.legacy
@pytest.mark.integration
def test_multi_source_fusion_example():
    payload = build_multi_source_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'orders_multi_source_fusion'
    assert ('merge_sources', 'load_ddb') in payload['edges']
    assert ('merge_sources', 'load_csv') in payload['edges']
    assert payload['rows_in']['rdbms'] == 2
    assert payload['rows_in']['csv'] == 2
    assert payload['rows_fused'] == 3
    assert payload['rows_out']['load_ddb'] == 3
    assert payload['rows_out']['load_csv'] == 3
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['csv'] is True
    assert isinstance(payload['faker_used'], bool)
    assert 'merge_sources --> load_ddb' in payload['mermaid']


@feature('data-platform')
@story('multi-source-pit')
@pytest.mark.legacy
@pytest.mark.integration
def test_multi_source_pit_example():
    payload = build_multi_source_pit_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'orders_multi_source_pit'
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


@pytest.mark.integration
@pytest.mark.legacy
def test_cdc_pit_poc_example():
    payload = build_cdc_pit_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'orders_cdc_pit'
    assert payload['rows_in'] == 4
    assert payload['zipper_rows'] == 4
    assert payload['rows_out']['load_zipper'] == 4
    assert payload['rows_out']['load_checkpoint'] == 1
    assert payload['sinks_written']['dolphindb'] is True
    assert payload['sinks_written']['checkpoint'] is True
    assert 'merge_zipper --> select_zipper' in payload['mermaid']


@feature('data-platform')
@story('binlog-cdc')
@pytest.mark.legacy
@pytest.mark.integration
def test_binlog_cdc_pit_example():
    payload = build_binlog_cdc_payload()
    attach_json('payload', payload)
    assert payload['name'] == 'orders_binlog_cdc_pit'
    assert payload['rows_in'] == 6
    assert payload['zipper_rows']['orders'] == 4
    assert payload['zipper_rows']['customers'] == 2
    metrics = payload['metrics']
    orders_checkpoint = payload['checkpoints']['orders']
    customers_checkpoint = payload['checkpoints']['customers']
    stream_checkpoint = payload['checkpoints']['stream']
    checkpoint_consistency = payload['checkpoint_consistency']
    attach_json('metrics', metrics)
    attach_json('checkpoint_orders', orders_checkpoint)
    attach_json('checkpoint_customers', customers_checkpoint)
    attach_json('checkpoint_stream', stream_checkpoint)
    attach_json('checkpoint_consistency', checkpoint_consistency)
    assert metrics['events_total'] == 6
    assert metrics['ops']['c'] == 3
    assert metrics['ops']['u'] == 2
    assert metrics['ops']['d'] == 1
    assert metrics['tables']['orders'] == 4
    assert metrics['tables']['customers'] == 2
    assert metrics['lag_seconds']['min'] == 1
    assert metrics['lag_seconds']['max'] == 1
    assert metrics['binlog']['files']['mysql-bin.000001'] == 4
    assert metrics['binlog']['files']['mysql-bin.000002'] == 2
    assert metrics['source_seq']['monotonic'] is True
    assert orders_checkpoint['last_source_seq'] == metrics['source_seq']['max']
    assert orders_checkpoint['last_source_ts'] == '2026-01-01T10:10:00'
    assert orders_checkpoint['last_binlog_file'] == 'mysql-bin.000002'
    assert orders_checkpoint['last_log_pos'] == 80
    assert orders_checkpoint['last_gtid'] == 'uuid:4'
    assert customers_checkpoint['last_source_ts'] == '2026-01-01T10:05:00'
    assert customers_checkpoint['last_binlog_file'] == 'mysql-bin.000002'
    assert customers_checkpoint['last_log_pos'] == 70
    assert customers_checkpoint['last_gtid'] == 'uuid:3-1'
    assert stream_checkpoint['last_source_ts'] == '2026-01-01T10:10:00'
    assert stream_checkpoint['last_binlog_file'] == 'mysql-bin.000002'
    assert stream_checkpoint['last_log_pos'] == 80
    assert checkpoint_consistency['stream_ge_orders'] is True
    assert checkpoint_consistency['stream_ge_customers'] is True
    assert checkpoint_consistency['stream_eq_max_table'] is True
    assert payload['rows_out']['load_orders_zipper'] == 4
    assert payload['rows_out']['load_customers_zipper'] == 2
    assert payload['rows_out']['load_orders_checkpoint'] == 1
    assert payload['rows_out']['load_customers_checkpoint'] == 1
    assert payload['rows_out']['load_stream_checkpoint'] == 1
    assert payload['rows_out']['load_metrics'] == 1
    assert payload['sinks_written']['orders_zipper'] is True
    assert payload['sinks_written']['customers_zipper'] is True
    assert payload['sinks_written']['orders_checkpoint'] is True
    assert payload['sinks_written']['customers_checkpoint'] is True
    assert payload['sinks_written']['stream_checkpoint'] is True
    assert payload['sinks_written']['metrics'] is True
    assert 'extract_binlog --> route_events' in payload['mermaid']


@feature('data-platform')
@story('stage1-monitoring')
@pytest.mark.integration
def test_stage1_monitoring_example():
    payload = build_stage1_monitoring_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage1'
    assert payload['zipper_rows'] == 4
    assert payload['checkpoint']['last_source_seq'] == 4
    assert payload['monitoring']['run.failure_rate'] == 0.1


@feature('data-platform')
@story('stage2-governance')
@pytest.mark.integration
def test_stage2_governance_example():
    payload = build_stage2_governance_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage2'
    assert payload['catalog_entries'] == payload['datasets']
    assert payload['lineage_edges'] >= 1


@feature('data-platform')
@story('stage3-streaming')
@pytest.mark.integration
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


@feature('data-platform')
@story('stage4-compliance')
@pytest.mark.integration
def test_stage4_compliance_example():
    payload = build_stage4_compliance_payload_summary()
    attach_json('payload', payload)
    assert payload['stage'] == 'stage4'
    assert payload['access']['analyst'] is False
    assert payload['access']['platform'] is True
    assert payload['cost']['status'] in ('ok', 'warn', 'throttle', 'freeze')


def _run_wsgi(app, environ):
    captured = {}

    def start_response(status, headers):
        captured['status'] = status
        captured['headers'] = dict(headers)

    body = b''.join(app(environ, start_response))
    return captured['status'], captured['headers'], body


@pytest.mark.integration
@pytest.mark.legacy
def test_wsgi_example_health_endpoint():
    status, headers, body = _run_wsgi(
        wsgi_app,
        {
            'PATH_INFO': '/health',
            'REQUEST_METHOD': 'GET',
        },
    )
    assert status.startswith('200')
    assert headers['Content-Type'] == 'application/json'
    payload = json.loads(body.decode('utf-8'))
    assert payload == {'status': 'ok'}


@pytest.mark.integration
@pytest.mark.legacy
def test_wsgi_example_root_endpoint():
    status, headers, body = _run_wsgi(
        wsgi_app,
        {
            'PATH_INFO': '/',
            'REQUEST_METHOD': 'GET',
            'HTTP_X_REQUEST_ID': 'req-123',
            'HTTP_X_USER_ID': 'user-1',
            'HTTP_X_TRACE_ID': 'trace-9',
        },
    )
    assert status.startswith('200')
    assert headers['Content-Type'] == 'application/json'
    payload = json.loads(body.decode('utf-8'))
    assert payload['request_id'] == 'req-123'
    assert payload['user_id'] == 'user-1'
    assert payload['trace_id'] == 'trace-9'
    assert payload['metadata'] == {}
