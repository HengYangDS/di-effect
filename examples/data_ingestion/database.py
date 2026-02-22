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
# Helpers
# ============================================================================


class FakePsycopg2:
    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('postgres', dsn, kwargs)


class FakePyMySQL:
    @staticmethod
    def connect(**kwargs: Any) -> Any:
        return ('mysql', kwargs)


class FakePyOdbc:
    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('mssql', dsn, kwargs)


class FakeRedis:
    @staticmethod
    def from_url(url: str, **kwargs: Any) -> Any:
        return ('redis', 'url', url, kwargs)

    class Redis:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs


class FakeKafkaConsumer:
    def __init__(self, *topics: str, **kwargs: Any) -> None:
        self.topics = topics
        self.kwargs = kwargs


class FakeKafkaProducer:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class FakeKafka:
    KafkaConsumer = FakeKafkaConsumer
    KafkaProducer = FakeKafkaProducer


class FakePikaURLParameters:
    def __init__(self, url: str) -> None:
        self.url = url


class FakePikaConnection:
    def __init__(self, params: Any) -> None:
        self.params = params


class FakePika:
    URLParameters = FakePikaURLParameters
    BlockingConnection = FakePikaConnection


class FakeDolphinDbSession:
    def __init__(self) -> None:
        self.connected = False
        self.args = None

    def connect(self, *args: Any) -> None:
        self.connected = True
        self.args = args


class FakeDolphinDb:
    @staticmethod
    def session() -> Any:
        return FakeDolphinDbSession()


class FakeDuckDB:
    @staticmethod
    def connect(path: str, **kwargs: Any) -> Any:
        return ('duckdb', path, kwargs)


def build_connector_demo() -> Dict[str, Any]:
    postgres = create_postgres_connection(
        'postgres://localhost', module=FakePsycopg2, connect_timeout=5
    )
    mysql = create_mysql_connection(
        'localhost',
        user='admin',
        password='ChangeMe_123!',
        database='db',
        module=FakePyMySQL,
    )
    mssql = create_mssql_connection('Driver=SQL;Server=localhost', module=FakePyOdbc)
    redis = create_redis_client(url='redis://localhost:6379/0', module=FakeRedis)
    duckdb = create_duckdb_connection('analytics.db', module=FakeDuckDB, read_only=True)
    dolphindb = create_dolphindb_session(
        DdbConfig('localhost:8848'),
        module=FakeDolphinDb,
    )

    kafka_consumer = create_kafka_consumer(
        ['market_ticks'],
        module=FakeKafka,
        bootstrap_servers='localhost:9092',
        group_id='a_share_demo',
    )
    kafka_producer = create_kafka_producer(module=FakeKafka, bootstrap_servers='localhost:9092')
    rabbitmq = create_rabbitmq_connection(
        'amqp://admin:ChangeMe_123!@localhost:5672',
        module=FakePika,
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
# Main
# ============================================================================


def main() -> int:
    payload = build_connector_demo()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
