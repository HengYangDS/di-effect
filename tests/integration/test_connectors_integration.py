"""Integration skeletons for DB/stream connectors (env-gated)."""

import os

import pytest

from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_db.dolphindb import create_dolphindb_session
from di_effect_db.duckdb import create_duckdb_connection
from di_effect_db.mongo import create_mongo_client
from di_effect_db.mssql import create_mssql_connection
from di_effect_db.mysql import create_mysql_connection
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer
from di_effect_stream.kafka import create_kafka_producer
from di_effect_stream.rabbitmq import create_rabbitmq_connection


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        pytest.skip(f'{name} not set')
    return value


def _require_optional(option, label: str) -> None:
    if not optional_available(option):
        pytest.skip(f'optional dependency missing: {label}')


@pytest.mark.integration
def test_postgres_connection_integration():
    dsn = _require_env('DI_EFFECT_IT_POSTGRES_DSN')
    _require_optional(optional('psycopg2-binary', import_path='psycopg2'), 'psycopg2')
    conn = create_postgres_connection(dsn)
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_mysql_connection_integration():
    host = _require_env('DI_EFFECT_IT_MYSQL_HOST')
    _require_optional(optional('pymysql'), 'pymysql')
    user = os.getenv('DI_EFFECT_IT_MYSQL_USER')
    password = os.getenv('DI_EFFECT_IT_MYSQL_PASSWORD')
    database = os.getenv('DI_EFFECT_IT_MYSQL_DATABASE')
    port_raw = os.getenv('DI_EFFECT_IT_MYSQL_PORT')
    port = int(port_raw) if port_raw else 3306
    conn = create_mysql_connection(
        host,
        user=user,
        password=password,
        database=database,
        port=port,
    )
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_mssql_connection_integration():
    dsn = _require_env('DI_EFFECT_IT_MSSQL_DSN')
    _require_optional(optional('pyodbc'), 'pyodbc')
    conn = create_mssql_connection(dsn)
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_mongo_client_integration():
    uri = _require_env('DI_EFFECT_IT_MONGO_URI')
    _require_optional(optional('pymongo'), 'pymongo')
    client = create_mongo_client(uri)
    closer = getattr(client, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_redis_client_integration():
    url = _require_env('DI_EFFECT_IT_REDIS_URL')
    _require_optional(optional('redis'), 'redis')
    client = create_redis_client(url=url)
    closer = getattr(client, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_kafka_clients_integration():
    bootstrap = _require_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP')
    _require_optional(optional('kafka-python', import_path='kafka'), 'kafka-python')
    consumer = create_kafka_consumer(
        ['events'],
        bootstrap_servers=bootstrap,
        group_id='di-effect-it',
        api_version_auto_timeout_ms=1000,
        request_timeout_ms=15000,
        consumer_timeout_ms=1000,
        max_poll_records=1,
    )
    producer = create_kafka_producer(
        bootstrap_servers=bootstrap,
        request_timeout_ms=1000,
    )
    consumer_close = getattr(consumer, 'close', None)
    if callable(consumer_close):
        consumer_close()
    producer_close = getattr(producer, 'close', None)
    if callable(producer_close):
        producer_close()


@pytest.mark.integration
def test_rabbitmq_connection_integration():
    url = _require_env('DI_EFFECT_IT_RABBITMQ_URL')
    _require_optional(optional('pika'), 'pika')
    connection = create_rabbitmq_connection(url)
    closer = getattr(connection, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_dolphindb_session_integration():
    url = _require_env('DI_EFFECT_IT_DOLPHINDB_URL')
    _require_optional(optional('dolphindb'), 'dolphindb')
    user = os.getenv('DI_EFFECT_IT_DOLPHINDB_USER')
    password = os.getenv('DI_EFFECT_IT_DOLPHINDB_PASSWORD')
    session = create_dolphindb_session(url, user=user, password=password)
    closer = getattr(session, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_duckdb_connection_integration():
    path = _require_env('DI_EFFECT_IT_DUCKDB_PATH')
    _require_optional(optional('duckdb'), 'duckdb')
    conn = create_duckdb_connection(path)
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()
