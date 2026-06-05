"""Factory helpers for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from examples.core._factory.interfaces import ConfigT
from examples.core._factory.interfaces import Database
from examples.core._factory.interfaces import DatabaseT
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


def _create_database_injector(
    config_type: type[ConfigT],
    database_type: type[DatabaseT],
) -> Injector:
    """Factory helper to create injector with specific database implementation.

    Notes:
        This eliminates code duplication and demonstrates clean configuration patterns.
    """
    injector = (
        Injector()
        .register(config_type, scope=Scope.SINGLETON)
        .register(database_type, scope=Scope.SINGLETON)
        .register(
            Database,
            factory=lambda: injector.resolve(database_type),
            scope=Scope.SINGLETON,
        )
        .register(DataService, scope=Scope.SINGLETON)
    )
    return injector
