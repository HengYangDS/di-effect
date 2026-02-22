"""Tools Layer: Database and Stream Connectors.

Architecture Layer: Tools (Composition Utilities)
Tool: Connector factory functions for databases and streams
Reference: di-effect-db, di-effect-stream packages

Run: python -m examples.data_ingestion.database
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict

from di_effect_db.dolphindb.client import create_dolphindb_session
from di_effect_db.dolphindb.config import DdbConfig
from di_effect_db.duckdb import create_duckdb_connection
from di_effect_db.mssql import create_mssql_connection
from di_effect_db.mysql import create_mysql_connection
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer
from di_effect_stream.kafka import create_kafka_producer
from di_effect_stream.rabbitmq import create_rabbitmq_connection

# ============================================================================
# Public API
# ============================================================================


def build_connector_demo() -> Dict[str, Any]:
    """Build a connector payload using stubbed database and stream clients."""
    postgres = create_postgres_connection(
        'postgres://localhost', module=_FakePsycopg2, connect_timeout=5
    )
    mysql = create_mysql_connection(
        'localhost',
        user='admin',
        password='ChangeMe_123!',
        database='db',
        module=_FakePyMySQL,
    )
    mssql = create_mssql_connection('Driver=SQL;Server=localhost', module=_FakePyOdbc)
    redis = create_redis_client(url='redis://localhost:6379/0', module=_FakeRedis)
    duckdb = create_duckdb_connection('analytics.db', module=_FakeDuckDB, read_only=True)
    dolphindb = create_dolphindb_session(
        DdbConfig('localhost:8848'),
        module=_FakeDolphinDb,
    )

    kafka_consumer = create_kafka_consumer(
        ['market_ticks'],
        module=_FakeKafka,
        bootstrap_servers='localhost:9092',
        group_id='a_share_demo',
    )
    kafka_producer = create_kafka_producer(
        module=_FakeKafka,
        bootstrap_servers='localhost:9092',
    )
    rabbitmq = create_rabbitmq_connection(
        'amqp://admin:ChangeMe_123!@localhost:5672',
        module=_FakePika,
    )

    return {
        'postgres': postgres,
        'mysql': mysql,
        'mssql': mssql,
        'redis': redis,
        'duckdb': duckdb,
        'dolphindb': dolphindb,
        'kafka_consumer': kafka_consumer,
        'kafka_producer': kafka_producer,
        'rabbitmq': rabbitmq,
    }


# ============================================================================
# Helpers
# ============================================================================


class _FakePsycopg2:
    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('postgres', dsn, kwargs)


class _FakePyMySQL:
    @staticmethod
    def connect(**kwargs: Any) -> Any:
        return ('mysql', kwargs)


class _FakePyOdbc:
    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('mssql', dsn, kwargs)


class _FakeRedis:
    @staticmethod
    def from_url(url: str, **kwargs: Any) -> Any:
        return ('redis', 'url', url, kwargs)

    class Redis:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs


class _FakeKafkaConsumer:
    def __init__(self, *topics: str, **kwargs: Any) -> None:
        self.topics = topics
        self.kwargs = kwargs


class _FakeKafkaProducer:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class _FakeKafka:
    KafkaConsumer = _FakeKafkaConsumer
    KafkaProducer = _FakeKafkaProducer


class _FakePikaURLParameters:
    def __init__(self, url: str) -> None:
        self.url = url


class _FakePikaConnection:
    def __init__(self, params: Any) -> None:
        self.params = params


class _FakePika:
    URLParameters = _FakePikaURLParameters
    BlockingConnection = _FakePikaConnection


class _FakeDolphinDbSession:
    def __init__(self) -> None:
        self.connected = False
        self.args = None

    def connect(self, *args: Any) -> None:
        self.connected = True
        self.args = args


class _FakeDolphinDb:
    @staticmethod
    def session() -> Any:
        return _FakeDolphinDbSession()


class _FakeDuckDB:
    @staticmethod
    def connect(path: str, **kwargs: Any) -> Any:
        return ('duckdb', path, kwargs)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_connector_demo()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
