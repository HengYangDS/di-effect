"""Tools Layer: Factory Pattern with DI.

Architecture Layer: Tools (Composition Utilities)
Pattern: Factory pattern combined with dependency injection
Reference: ADR-012 (DI boundaries)

Run: python -m examples.tools.patterns.factory_pattern
"""

from typing import Protocol

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Abstract Interfaces
# ============================================================================


class DatabaseConfig(Protocol):
    """Database configuration protocol."""

    @property
    def connection_string(self) -> str:
        """Get connection string."""
        ...


class Database(Protocol):
    """Database protocol."""

    def connect(self) -> str:
        """Connect to database."""
        ...

    def query(self, sql: str) -> str:
        """Execute query."""
        ...


# ============================================================================
# Concrete Implementations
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

    def __init__(self, config: Inject[PostgresConfig]) -> None:
        self.config = config
        print(f'[PostgresDB] Created with {config.connection_string}')

    def connect(self) -> str:
        return f'[PostgresDB] Connected to {self.config.connection_string}'

    def query(self, sql: str) -> str:
        return f'[PostgresDB] Executed: {sql}'


class MySQLDatabase:
    """MySQL database implementation."""

    def __init__(self, config: Inject[MySQLConfig]) -> None:
        self.config = config
        print(f'[MySQLDB] Created with {config.connection_string}')

    def connect(self) -> str:
        return f'[MySQLDB] Connected to {self.config.connection_string}'

    def query(self, sql: str) -> str:
        return f'[MySQLDB] Executed: {sql}'


# ============================================================================
# Factory Functions
# ============================================================================


def create_postgres_database(config: Inject[PostgresConfig]) -> Database:
    """Factory for PostgreSQL database."""
    return PostgresDatabase(config)


def create_mysql_database(config: Inject[MySQLConfig]) -> Database:
    """Factory for MySQL database."""
    return MySQLDatabase(config)


# ============================================================================
# Service Using Factory
# ============================================================================


class DataService:
    """Service that uses database via factory."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
        print('[DataService] Created')

    def process(self) -> str:
        """Process data."""
        connection = self.db.connect()
        result = self.db.query('SELECT * FROM users')
        return f'{connection}\n  {result}'


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate factory pattern with DI."""
    print('=' * 70)
    print('Tools Layer: Factory Pattern with DI')
    print('=' * 70)
    print()

    # Example 1: PostgreSQL implementation
    print('Example 1: Using PostgreSQL')
    injector_pg = Injector()
    injector_pg.register(PostgresConfig, scope=Scope.SINGLETON)
    injector_pg.register(PostgresDatabase, scope=Scope.SINGLETON)
    # Register PostgresDatabase as Database
    pg_db = injector_pg.resolve(PostgresDatabase)
    injector_pg.register(Database, lambda: pg_db, scope=Scope.SINGLETON)
    injector_pg.register(DataService)

    service_pg = injector_pg.resolve(DataService)
    print(f'Result:\n  {service_pg.process()}')
    print()

    # Example 2: MySQL implementation
    print('Example 2: Using MySQL')
    injector_my = Injector()
    injector_my.register(MySQLConfig, scope=Scope.SINGLETON)
    injector_my.register(MySQLDatabase, scope=Scope.SINGLETON)
    # Register MySQLDatabase as Database
    my_db = injector_my.resolve(MySQLDatabase)
    injector_my.register(Database, lambda: my_db, scope=Scope.SINGLETON)
    injector_my.register(DataService)

    service_my = injector_my.resolve(DataService)
    print(f'Result:\n  {service_my.process()}')
    print()

    # Example 3: Switching implementations
    print('Example 3: Switching implementations at runtime')
    print('  - Same DataService code')
    print('  - Different database implementation')
    print('  - Configured via injector registration')
    print()

    print('=' * 70)
    print('[OK] Factory pattern demonstrated')
    print('=' * 70)
    print()
    print('Key Pattern Points:')
    print('  - Register concrete classes to abstract protocols')
    print('  - Services depend on abstract protocols (Database)')
    print('  - Injector resolves correct implementation')
    print('  - Easy to swap implementations without changing service code')
    print()
    print('Next: tools/patterns/decorator_pattern.py')
    print('=' * 70)


if __name__ == '__main__':
    main()
