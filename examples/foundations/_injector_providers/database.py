"""Database types for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen
from examples._runtime.output import example_module_output

# ============================================================================
# Public API
# ============================================================================


@frozen
class DatabaseConfig:
    """Database configuration."""

    host: str
    port: int
    database: str

    def __repr__(self) -> str:
        return f'DatabaseConfig(host={self.host}, port={self.port}, db={self.database})'


class DatabaseConnection:
    """Database connection (expensive to create)."""

    def __init__(self, config: DatabaseConfig) -> None:
        """Create connection from config."""
        self.config = config
        self.connected = False
        example_module_output(__name__).info(
            'database_connection_created',
            host=config.host,
            port=config.port,
        )

    def connect(self) -> None:
        """Establish connection."""
        if not self.connected:
            example_module_output(__name__).info(
                'database_connection_connect', database=self.config.database
            )
            self.connected = True

    def query(self, sql: str) -> str:
        """Execute a query."""
        if not self.connected:
            self.connect()
        return f'Result from {self.config.database}: {sql}'
