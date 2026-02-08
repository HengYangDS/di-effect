"""Integration skeletons for DB/stream connectors (env/default + stub fallback)."""

import os

import pytest

from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_db.dolphindb import create_dolphindb_session
from di_effect_db.duckdb import create_duckdb_connection
from di_effect_db.mssql import create_mssql_connection
from di_effect_db.mysql import create_mysql_connection
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer
from di_effect_stream.kafka import create_kafka_producer
from di_effect_stream.rabbitmq import create_rabbitmq_connection


def _env_or_default(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value else default


def _use_real() -> bool:
    return os.getenv('DI_EFFECT_IT_REAL') == '1'


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _skip_if(name: str, reason: str) -> None:
    if _env_bool(name, default=False):
        pytest.skip(reason)


def _require_real(option, label: str):
    if not optional_available(option):
        raise AssertionError(f'{label} missing while DI_EFFECT_IT_REAL=1')
    return option.require(label)


class _StubConnection:
    def __init__(self, label: str = 'stub') -> None:
        self.label = label
        self.closed = False

    def close(self) -> None:
        self.closed = True


class _StubPsycopg2:
    def connect(self, *_args, **_kwargs):
        return _StubConnection('postgres')


class _StubPyMySQL:
    def connect(self, **_kwargs):
        return _StubConnection('mysql')


class _StubPyOdbc:
    def connect(self, *_args, **_kwargs):
        return _StubConnection('mssql')


class _StubRedis:
    def __init__(self, **_kwargs):
        self.closed = False

    def close(self) -> None:
        self.closed = True


class _StubRedisModule:
    def from_url(self, *_args, **_kwargs):
        return _StubRedis()

    class Redis(_StubRedis):
        pass


class _StubKafkaModule:
    class KafkaConsumer:
        def __init__(self, *_args, **_kwargs):
            self.closed = False

        def close(self) -> None:
            self.closed = True

    class KafkaProducer:
        def __init__(self, **_kwargs):
            self.closed = False

        def close(self) -> None:
            self.closed = True


class _StubPikaModule:
    class URLParameters:
        def __init__(self, url):
            self.url = url

    class BlockingConnection(_StubConnection):
        def __init__(self, _params):
            super().__init__('rabbitmq')


class _StubDdbSession:
    def __init__(self):
        self.connected = False
        self.closed = False

    def connect(self, *_args, **_kwargs):
        self.connected = True

    def close(self) -> None:
        self.closed = True


class _StubDolphinDbModule:
    def session(self):
        return _StubDdbSession()


class _StubDuckDbModule:
    def connect(self, *_args, **_kwargs):
        return _StubConnection('duckdb')


@pytest.mark.integration
def test_postgres_connection_integration():
    _skip_if('DI_EFFECT_IT_SKIP_POSTGRES', 'postgres skipped via DI_EFFECT_IT_SKIP_POSTGRES')
    dsn = _env_or_default('DI_EFFECT_IT_POSTGRES_DSN', 'postgres://admin:DI_Effect_666!@localhost:5432/db')
    option = optional('psycopg2-binary', import_path='psycopg2')
    module = _require_real(option, 'psycopg2') if _use_real() else _StubPsycopg2()
    conn = create_postgres_connection(dsn, module=module)
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_mysql_connection_integration():
    _skip_if('DI_EFFECT_IT_SKIP_MYSQL', 'mysql skipped via DI_EFFECT_IT_SKIP_MYSQL')
    host = _env_or_default('DI_EFFECT_IT_MYSQL_HOST', 'localhost')
    option = optional('pymysql')
    module = _require_real(option, 'pymysql') if _use_real() else _StubPyMySQL()
    user = _env_or_default('DI_EFFECT_IT_MYSQL_USER', 'admin')
    password = _env_or_default('DI_EFFECT_IT_MYSQL_PASSWORD', 'DI_Effect_666!')
    database = _env_or_default('DI_EFFECT_IT_MYSQL_DATABASE', 'app_db')
    port_raw = _env_or_default('DI_EFFECT_IT_MYSQL_PORT', '3306')
    port = int(port_raw) if port_raw else 3306
    conn = create_mysql_connection(
        host,
        user=user,
        password=password,
        database=database,
        port=port,
        module=module,
    )
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_mssql_connection_integration():
    _skip_if('DI_EFFECT_IT_SKIP_MSSQL', 'mssql skipped via DI_EFFECT_IT_SKIP_MSSQL')
    dsn = _env_or_default(
        'DI_EFFECT_IT_MSSQL_DSN',
        'Driver=SQL Server;Server=localhost,1433;Database=master;UID=sa;PWD=DI_Effect_666!',
    )
    option = optional('pyodbc')
    module = _require_real(option, 'pyodbc') if _use_real() else _StubPyOdbc()
    conn = create_mssql_connection(dsn, module=module)
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_redis_client_integration():
    _skip_if('DI_EFFECT_IT_SKIP_REDIS', 'redis skipped via DI_EFFECT_IT_SKIP_REDIS')
    url = _env_or_default('DI_EFFECT_IT_REDIS_URL', 'redis://localhost:6379/0')
    option = optional('redis')
    module = _require_real(option, 'redis') if _use_real() else _StubRedisModule()
    client = create_redis_client(url=url, module=module)
    closer = getattr(client, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_kafka_clients_integration():
    _skip_if('DI_EFFECT_IT_SKIP_KAFKA', 'kafka skipped via DI_EFFECT_IT_SKIP_KAFKA')
    bootstrap = _env_or_default('DI_EFFECT_IT_KAFKA_BOOTSTRAP', 'localhost:9092')
    option = optional('kafka-python', import_path='kafka')
    module = _require_real(option, 'kafka') if _use_real() else _StubKafkaModule()
    consumer = create_kafka_consumer(
        ['events'],
        module=module,
        bootstrap_servers=bootstrap,
        group_id='di-effect-it',
        api_version_auto_timeout_ms=1000,
        request_timeout_ms=15000,
        consumer_timeout_ms=1000,
        max_poll_records=1,
    )
    producer = create_kafka_producer(
        module=module,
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
    _skip_if('DI_EFFECT_IT_SKIP_RABBITMQ', 'rabbitmq skipped via DI_EFFECT_IT_SKIP_RABBITMQ')
    url = _env_or_default('DI_EFFECT_IT_RABBITMQ_URL', 'amqp://admin:DI_Effect_666!@localhost:5672')
    option = optional('pika')
    module = _require_real(option, 'pika') if _use_real() else _StubPikaModule()
    connection = create_rabbitmq_connection(url, module=module)
    closer = getattr(connection, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_dolphindb_session_integration():
    _skip_if('DI_EFFECT_IT_SKIP_DOLPHINDB', 'dolphindb skipped via DI_EFFECT_IT_SKIP_DOLPHINDB')
    url = _env_or_default('DI_EFFECT_IT_DOLPHINDB_URL', 'localhost:8848')
    option = optional('dolphindb')
    module = _require_real(option, 'dolphindb') if _use_real() else _StubDolphinDbModule()
    user = _env_or_default('DI_EFFECT_IT_DOLPHINDB_USER', 'admin')
    password = _env_or_default('DI_EFFECT_IT_DOLPHINDB_PASSWORD', 'DI_Effect_666!')
    session = create_dolphindb_session(url, user=user, password=password, dolphindb_module=module)
    closer = getattr(session, 'close', None)
    if callable(closer):
        closer()


@pytest.mark.integration
def test_duckdb_connection_integration():
    _skip_if('DI_EFFECT_IT_SKIP_DUCKDB', 'duckdb skipped via DI_EFFECT_IT_SKIP_DUCKDB')
    path = _env_or_default('DI_EFFECT_IT_DUCKDB_PATH', './var/data/duckdb/warehouse.duckdb')
    option = optional('duckdb')
    module = _require_real(option, 'duckdb') if _use_real() else _StubDuckDbModule()
    conn = create_duckdb_connection(path, module=module)
    closer = getattr(conn, 'close', None)
    if callable(closer):
        closer()
