"""Smoke tests for examples."""

import json

import pytest

from examples.connectors_basic import build_connector_demo
from examples.dataframe_io_basic import build_dataframe_io_demo
from examples.data_platform_cdc_pit_poc import build_cdc_pit_payload
from examples.data_platform_binlog_cdc_poc import build_binlog_cdc_payload
from examples.data_platform_db_object_store_poc import build_db_object_store_payload
from examples.data_platform_multi_sink_poc import build_multi_sink_payload
from examples.data_platform_multi_source_fusion_poc import build_multi_source_payload
from examples.data_platform_multi_source_pit_poc import build_multi_source_pit_payload
from examples.data_platform_rdbms_poc import build_rdbms_payload
from examples.orchestration_minimal import build_export
from examples.orchestration_minimal import build_strict_issues
from examples.pipeline_mermaid import build_mermaid
from examples.web_service_wsgi import app as wsgi_app
from tests._allure import attach_json
from tests._allure import feature
from tests._allure import story


@pytest.mark.integration
def test_orchestration_minimal_export():
    payload = build_export()
    assert payload['name'] == 'etl'
    assert payload['order'] == ('extract', 'transform')
    assert payload['edges'] == (('extract', 'transform'),)


@pytest.mark.integration
def test_orchestration_minimal_strict_issues_returns_list():
    issues = build_strict_issues()
    assert isinstance(issues, list)


@pytest.mark.integration
def test_pipeline_mermaid_export():
    diagram = build_mermaid()
    assert diagram.splitlines()[0] == 'flowchart TD'
    assert 'extract --> transform' in diagram


@pytest.mark.integration
def test_dataframe_io_example():
    payload = build_dataframe_io_demo()
    assert payload['csv_read'][0] in ('pandas', 'polars')
    assert payload['csv_write'][0] in ('pandas', 'polars')
    assert payload['parquet_read'][0] in ('pandas', 'polars')
    assert payload['parquet_write'][0] in ('pandas', 'polars')
    assert payload['feather_read'][0] == 'arrow'
    assert payload['feather_write'][0] in ('pandas', 'polars')


@pytest.mark.integration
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
    assert payload['name'] == 'orders_multi_sink'
    assert ('transform_orders', 'load_csv') in payload['edges']
    assert ('transform_orders', 'load_json') in payload['edges']
    assert payload['rows_in'] == 2
    assert payload['rows_out']['load_csv'] == 2
    assert payload['rows_out']['load_json'] == 2
    assert payload['sinks_written']['csv'] is True
    assert payload['sinks_written']['json'] is True
    assert 'transform_orders --> load_csv' in payload['mermaid']


@pytest.mark.integration
def test_db_object_store_example():
    payload = build_db_object_store_payload()
    object_to_db = payload['object_to_db']
    db_to_object = payload['db_to_object']
    assert object_to_db['name'] == 'orders_object_store_to_db'
    assert object_to_db['rows_in'] == 2
    assert object_to_db['rows_out'] == 2
    assert object_to_db['db_written'] is True
    assert 'extract_orders --> transform_orders' in object_to_db['mermaid']
    assert db_to_object['name'] == 'orders_db_to_object_store'
    assert db_to_object['rows_in'] == 2
    assert db_to_object['rows_out'] == 2
    assert db_to_object['object_written'] is True
    assert 'extract_db --> prepare_export' in db_to_object['mermaid']


@pytest.mark.integration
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


@feature('data-platform')
@story('multi-source-fusion')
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


def _run_wsgi(app, environ):
    captured = {}

    def start_response(status, headers):
        captured['status'] = status
        captured['headers'] = dict(headers)

    body = b''.join(app(environ, start_response))
    return captured['status'], captured['headers'], body


@pytest.mark.integration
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
