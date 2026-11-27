"""Demo payload builder for the database connector example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_adapters.cache.redis import create_redis_client
from di_effect_adapters.database.backends.duckdb import create_duckdb_connection
from di_effect_adapters.database.backends.mssql import create_mssql_connection
from di_effect_adapters.database.backends.mysql import create_mysql_connection
from di_effect_adapters.database.backends.postgres import create_postgres_connection
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_orchestration.stream.kafka import create_kafka_consumer
from di_effect_orchestration.stream.kafka import create_kafka_producer
from di_effect_orchestration.stream.rabbitmq import create_rabbitmq_connection
from examples.data_platform.ingestion._database.constants import DOLPHINDB_URL
from examples.data_platform.ingestion._database.constants import DUCKDB_PATH
from examples.data_platform.ingestion._database.constants import DUCKDB_READ_ONLY
from examples.data_platform.ingestion._database.constants import KAFKA_BOOTSTRAP
from examples.data_platform.ingestion._database.constants import KAFKA_GROUP
from examples.data_platform.ingestion._database.constants import KAFKA_TOPICS
from examples.data_platform.ingestion._database.constants import MSSQL_DSN
from examples.data_platform.ingestion._database.constants import MYSQL_DATABASE
from examples.data_platform.ingestion._database.constants import MYSQL_HOST
from examples.data_platform.ingestion._database.constants import MYSQL_PASSWORD
from examples.data_platform.ingestion._database.constants import MYSQL_USER
from examples.data_platform.ingestion._database.constants import POSTGRES_DSN
from examples.data_platform.ingestion._database.constants import POSTGRES_TIMEOUT_S
from examples.data_platform.ingestion._database.constants import RABBITMQ_URL
from examples.data_platform.ingestion._database.constants import REDIS_URL
from examples.data_platform.ingestion._database.fakes import _FakeDolphinDb
from examples.data_platform.ingestion._database.fakes import _FakeDuckDB
from examples.data_platform.ingestion._database.fakes import _FakeKafka
from examples.data_platform.ingestion._database.fakes import _FakePika
from examples.data_platform.ingestion._database.fakes import _FakePsycopg2
from examples.data_platform.ingestion._database.fakes import _FakePyMySQL
from examples.data_platform.ingestion._database.fakes import _FakePyOdbc
from examples.data_platform.ingestion._database.fakes import _FakeRedis

# ============================================================================
# Public API
# ============================================================================


def build_connector_demo() -> dict[str, Any]:
    """Build a connector payload using stubbed database and stream clients."""
    postgres = create_postgres_connection(
        POSTGRES_DSN,
        module=_FakePsycopg2,
        connect_timeout=POSTGRES_TIMEOUT_S,
    )
    mysql = create_mysql_connection(
        MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        module=_FakePyMySQL,
    )
    mssql = create_mssql_connection(MSSQL_DSN, module=_FakePyOdbc)
    redis = create_redis_client(url=REDIS_URL, module=_FakeRedis)
    duckdb = create_duckdb_connection(
        DUCKDB_PATH,
        module=_FakeDuckDB,
        read_only=DUCKDB_READ_ONLY,
    )
    dolphindb = create_dolphindb_session(
        DdbConnectionConfig(endpoint=DOLPHINDB_URL),
        module=_FakeDolphinDb,
    )

    kafka_consumer = create_kafka_consumer(
        KAFKA_TOPICS,
        module=_FakeKafka,
        bootstrap_servers=KAFKA_BOOTSTRAP,
        group_id=KAFKA_GROUP,
    )
    kafka_producer = create_kafka_producer(
        module=_FakeKafka,
        bootstrap_servers=KAFKA_BOOTSTRAP,
    )
    rabbitmq = create_rabbitmq_connection(
        RABBITMQ_URL,
        module=_FakePika,
    )

    return {
        "postgres": postgres,
        "mysql": mysql,
        "mssql": mssql,
        "redis": redis,
        "duckdb": duckdb,
        "dolphindb": dolphindb,
        "kafka_consumer": kafka_consumer,
        "kafka_producer": kafka_producer,
        "rabbitmq": rabbitmq,
    }
