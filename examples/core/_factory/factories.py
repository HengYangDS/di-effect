"""Factory helpers for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from examples.core._factory.interfaces import Database
from examples.core._factory.mysql import MySQLConfig
from examples.core._factory.mysql import MySQLDatabase
from examples.core._factory.postgres import PostgresConfig
from examples.core._factory.postgres import PostgresDatabase
from examples.core._factory.services import DataService

# ============================================================================
# Private Helpers
# ============================================================================


def _create_postgres_database(config: Inject[PostgresConfig]) -> Database:
    """Factory for PostgreSQL database."""
    return PostgresDatabase(config)


def _create_mysql_database(config: Inject[MySQLConfig]) -> Database:
    """Factory for MySQL database."""
    return MySQLDatabase(config)


def _create_postgres_injector() -> Injector:
    """Create an injector that binds ``Database`` to the PostgreSQL provider."""
    injector = Injector()
    injector.register(PostgresConfig, scope=Scope.SINGLETON)
    injector.register(Database, factory=_create_postgres_database, scope=Scope.SINGLETON)
    injector.register(DataService, scope=Scope.SINGLETON)
    return injector


def _create_mysql_injector() -> Injector:
    """Create an injector that binds ``Database`` to the MySQL provider."""
    injector = Injector()
    injector.register(MySQLConfig, scope=Scope.SINGLETON)
    injector.register(Database, factory=_create_mysql_database, scope=Scope.SINGLETON)
    injector.register(DataService, scope=Scope.SINGLETON)
    return injector
