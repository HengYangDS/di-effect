"""Smoke tests for examples."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from examples.data_ingestion.database import build_connector_demo
from examples.dsl_and_pipelines.pipeline import build_export
from examples.dsl_and_pipelines.pipeline import build_mermaid
from examples.dsl_and_pipelines.pipeline import build_strict_issues
from examples.foundations.effect_basics import Config
from examples.foundations.effect_basics import build_url
from examples.orchestration.web_flask import app as wsgi_app

# ============================================================================
# Helpers
# ============================================================================

pytestmark = pytest.mark.integration


def _run_wsgi(app, environ):
    """Run wsgi."""
    captured = {}

    def start_response(status, headers):
        captured['status'] = status
        captured['headers'] = dict(headers)

    body = b''.join(app(environ, start_response))
    return captured['status'], captured['headers'], body


# ============================================================================
# Tests
# ============================================================================


def test_pipeline_export():
    payload = build_export()
    assert payload['name'] == 'a_share_daily_etl'
    assert payload['order'] == ('extract', 'transform')
    assert payload['edges'] == (('extract', 'transform'),)


def test_pipeline_strict_issues_returns_list():
    issues = build_strict_issues()
    assert isinstance(issues, list)


def test_pipeline_mermaid_export():
    diagram = build_mermaid()
    assert diagram.splitlines()[0] == 'flowchart TD'
    assert 'extract_bars --> compute_factors' in diagram


def test_effect_example_builds_url():
    effect = build_url('key123')
    result = effect.run(Config(api_key='key123', timeout=1))
    assert result.is_success()
    assert result.value.endswith('key=key123')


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
