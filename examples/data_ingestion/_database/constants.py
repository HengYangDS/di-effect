"""Constants for the database connector example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.config.env import get_env_list

# ============================================================================
# Config
# ============================================================================

ENV_PREFIX = 'DI_EFFECT_EXAMPLE_DATA_INGESTION_DATABASE_'


def _env(key: str, default: object) -> object:
    return get_env(f'{ENV_PREFIX}{key}', default=default)


def _env_int(key: str, default: int) -> int:
    return get_env_int(f'{ENV_PREFIX}{key}', default=default)


def _env_bool(key: str, default: bool) -> bool:
    return get_env_bool(f'{ENV_PREFIX}{key}', default=default)


def _env_list(key: str, default: list) -> list:
    return get_env_list(f'{ENV_PREFIX}{key}', default=default)


POSTGRES_DSN = _env('POSTGRES_DSN', 'postgres://host:5432/db')
POSTGRES_TIMEOUT_S = _env_int('POSTGRES_TIMEOUT_S', 5)
MYSQL_HOST = _env('MYSQL_HOST', 'host')
MYSQL_USER = _env('MYSQL_USER', 'user')
MYSQL_PASSWORD = _env('MYSQL_PASSWORD', '')
MYSQL_DATABASE = _env('MYSQL_DATABASE', 'db')
MSSQL_DSN = _env('MSSQL_DSN', 'Driver=SQL Server;Server=host;Database=db;UID=user;PWD=pass')
REDIS_URL = _env('REDIS_URL', 'redis://host:6379/0')
DUCKDB_PATH = _env('DUCKDB_PATH', 'analytics.db')
DUCKDB_READ_ONLY = _env_bool('DUCKDB_READ_ONLY', True)
DOLPHINDB_URL = _env('DOLPHINDB_URL', 'host:8848')
KAFKA_BOOTSTRAP = _env('KAFKA_BOOTSTRAP', 'host:9092')
KAFKA_TOPICS = _env_list('KAFKA_TOPICS', ['market_ticks'])
KAFKA_GROUP = _env('KAFKA_GROUP', 'a_share_demo')
RABBITMQ_URL = _env('RABBITMQ_URL', 'amqp://host:5672')
