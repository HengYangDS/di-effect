"""Concrete implementations for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._factory.interfaces import Database
from examples.foundations._factory.interfaces import DatabaseConfig

# ============================================================================
# Public API
# ============================================================================


class PostgresConfig:
    """PostgreSQL configuration."""

    def __init__(self) -> None:
        self._connection_string = 'postgresql://localhost:5432/mydb'

    @property
    def connection_string(self) -> str:
        return self._connection_string


class MySQLConfig:
    """MySQL configuration."""

    def __init__(self) -> None:
        self._connection_string = 'mysql://localhost:3306/mydb'

    @property
    def connection_string(self) -> str:
        return self._connection_string


class PostgresDatabase:
    """PostgreSQL database implementation."""

    def __init__(self, config: DatabaseConfig) -> None:
        self.config = config
        print(f'[PostgresDB] Created with {config.connection_string}')

    def connect(self) -> str:
        return f'[PostgresDB] Connected to {self.config.connection_string}'

    def query(self, sql: str) -> str:
        return f'[PostgresDB] Executed: {sql}'


class MySQLDatabase:
    """MySQL database implementation."""

    def __init__(self, config: DatabaseConfig) -> None:
        self.config = config
        print(f'[MySQLDB] Created with {config.connection_string}')

    def connect(self) -> str:
        return f'[MySQLDB] Connected to {self.config.connection_string}'

    def query(self, sql: str) -> str:
        return f'[MySQLDB] Executed: {sql}'
