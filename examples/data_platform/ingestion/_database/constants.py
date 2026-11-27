"""Constants for the database connector example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.config.env import get_env_list

# ============================================================================
# Types and Constants
# ============================================================================

ENV_PREFIX = "DI_EFFECT_EXAMPLE_DATA_INGESTION_DATABASE_"

# ============================================================================
# Private Helpers
# ============================================================================


def _env(key: str, default: object) -> object:
    """Read environment value."""
    return get_env(f"{ENV_PREFIX}{key}", default=default)


def _env_int(key: str, default: int) -> int:
    """Read environment value."""
    return get_env_int(f"{ENV_PREFIX}{key}", default=default)


def _env_bool(key: str, default: bool) -> bool:
    """Read environment value."""
    return get_env_bool(f"{ENV_PREFIX}{key}", default=default)


def _env_list(key: str, default: list) -> list:
    """Read environment value."""
    return get_env_list(f"{ENV_PREFIX}{key}", default=default)


# ============================================================================
# Module State
# ============================================================================

DEFAULT_HOST = resolve_default_host()
POSTGRES_DSN = _env("POSTGRES_DSN", f"postgres://{DEFAULT_HOST}:5432/db")
POSTGRES_TIMEOUT_S = _env_int("POSTGRES_TIMEOUT_S", 5)
MYSQL_HOST = _env("MYSQL_HOST", DEFAULT_HOST)
MYSQL_USER = _env("MYSQL_USER", "user")
MYSQL_PASSWORD = _env("MYSQL_PASSWORD", "")
MYSQL_DATABASE = _env("MYSQL_DATABASE", "db")
MSSQL_DSN = _env(
    "MSSQL_DSN",
    f"Driver=SQL Server;Server={DEFAULT_HOST};Database=db;UID=user;PWD=pass",
)
REDIS_URL = _env("REDIS_URL", f"redis://{DEFAULT_HOST}:6379/0")
DUCKDB_PATH = _env("DUCKDB_PATH", "analytics.db")
DUCKDB_READ_ONLY = _env_bool("DUCKDB_READ_ONLY", True)
DOLPHINDB_URL = _env("DOLPHINDB_URL", f"{DEFAULT_HOST}:8848")
KAFKA_BOOTSTRAP = _env("KAFKA_BOOTSTRAP", f"{DEFAULT_HOST}:9092")
KAFKA_TOPICS = _env_list("KAFKA_TOPICS", ["market_ticks"])
KAFKA_GROUP = _env("KAFKA_GROUP", "a_share_demo")
RABBITMQ_URL = _env("RABBITMQ_URL", f"amqp://{DEFAULT_HOST}:5672")
