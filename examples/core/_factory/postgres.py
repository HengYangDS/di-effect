"""PostgreSQL implementations for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from examples._runtime.output import example_output

from .interfaces import DatabaseConfig

# ============================================================================
# Public API
# ============================================================================


class PostgresConfig:
    """PostgreSQL configuration."""

    def __init__(self) -> None:
        default_host = resolve_default_host()
        self._connection_string = get_env(
            "DI_EFFECT_EXAMPLE_FACTORY_POSTGRES_DSN",
            default=f"postgresql://{default_host}:5432/mydb",
        )

    @property
    def connection_string(self) -> str:
        return self._connection_string


class PostgresDatabase:
    """PostgreSQL database implementation."""

    def __init__(self, config: DatabaseConfig) -> None:
        self.config = config
        example_output("di-effect.examples.factory").info(
            "postgres_db_created", connection_string=config.connection_string
        )

    def connect(self) -> str:
        return f"[PostgresDB] Connected to {self.config.connection_string}"

    def query(self, sql: str) -> str:
        return f"[PostgresDB] Executed: {sql}"
