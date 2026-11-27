"""MySQL implementations for the factory pattern example."""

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


class MySQLConfig:
    """MySQL configuration."""

    def __init__(self) -> None:
        default_host = resolve_default_host()
        self._connection_string = get_env(
            "DI_EFFECT_EXAMPLE_FACTORY_MYSQL_DSN",
            default=f"mysql://{default_host}:3306/mydb",
        )

    @property
    def connection_string(self) -> str:
        return self._connection_string


class MySQLDatabase:
    """MySQL database implementation."""

    def __init__(self, config: DatabaseConfig) -> None:
        self.config = config
        example_output("di-effect.examples.factory").info(
            "mysql_db_created", connection_string=config.connection_string
        )

    def connect(self) -> str:
        return f"[MySQLDB] Connected to {self.config.connection_string}"

    def query(self, sql: str) -> str:
        return f"[MySQLDB] Executed: {sql}"
