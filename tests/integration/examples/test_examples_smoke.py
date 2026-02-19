"""Smoke tests for examples."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from examples.connectors.connectors_basic import build_connector_demo
from examples.io.dataframe_io_basic import build_dataframe_io_demo
from examples.orchestration.orchestration_minimal import build_export
from examples.orchestration.orchestration_minimal import build_strict_issues
from examples.pipeline.pipeline_mermaid import build_mermaid
from examples.web.web_service_wsgi import app as wsgi_app

# ============================================================================
# Helpers
# ============================================================================

pytestmark = pytest.mark.integration


def _run_wsgi(app, environ):
    """Internal helper for run wsgi."""
    captured = {}

    def start_response(status, headers):
        captured['status'] = status
        captured['headers'] = dict(headers)

    body = b''.join(app(environ, start_response))
    return captured['status'], captured['headers'], body


# ============================================================================
# Tests
# ============================================================================


def test_orchestration_minimal_export():
    payload = build_export()
    assert payload['name'] == 'a_share_daily_etl'
    assert payload['order'] == ('extract', 'transform')
    assert payload['edges'] == (('extract', 'transform'),)


def test_orchestration_minimal_strict_issues_returns_list():
    issues = build_strict_issues()
    assert isinstance(issues, list)


def test_pipeline_mermaid_export():
    diagram = build_mermaid()
    assert diagram.splitlines()[0] == 'flowchart TD'
    assert 'extract_bars --> compute_factors' in diagram


def test_dataframe_io_example():
    payload = build_dataframe_io_demo()
    assert payload['csv_read'][0] in ('pandas', 'polars')
    assert payload['csv_write'][0] in ('pandas', 'polars')
    assert payload['parquet_read'][0] in ('pandas', 'polars')
    assert payload['parquet_write'][0] in ('pandas', 'polars')
    assert payload['feather_read'][0] == 'arrow'
    assert payload['feather_write'][0] in ('pandas', 'polars')


def test_connector_example():
    payload = build_connector_demo()
    assert payload['postgres'][0] == 'postgres'
    assert payload['mysql'][0] == 'mysql'
    assert payload['mssql'][0] == 'mssql'
    assert payload['redis'][0] == 'redis'
    assert payload['duckdb'][0] == 'duckdb'
    assert payload['kafka_consumer'].topics == ('market_ticks',)
    assert payload['kafka_producer'].kwargs['bootstrap_servers'] == 'localhost:9092'
    assert payload['rabbitmq'].params.url.startswith('amqp://')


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
    assert payload['universe'] == 'a_share'
    assert payload['service'] == 'factor_api'
    assert payload['metadata'] == {}
