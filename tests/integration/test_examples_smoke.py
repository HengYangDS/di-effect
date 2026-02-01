"""Smoke tests for examples."""

import json

import pytest

from examples.connectors_basic import build_connector_demo
from examples.dataframe_io_basic import build_dataframe_io_demo
from examples.data_platform_db_object_store_poc import build_db_object_store_payload
from examples.data_platform_multi_sink_poc import build_multi_sink_payload
from examples.orchestration_minimal import build_export
from examples.orchestration_minimal import build_strict_issues
from examples.pipeline_mermaid import build_mermaid
from examples.web_service_wsgi import app as wsgi_app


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
