"""Factory helpers for the factory pattern example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Type

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from examples.foundations._factory.implementations import MySQLConfig
from examples.foundations._factory.implementations import MySQLDatabase
from examples.foundations._factory.implementations import PostgresConfig
from examples.foundations._factory.implementations import PostgresDatabase
from examples.foundations._factory.interfaces import ConfigT
from examples.foundations._factory.interfaces import Database
from examples.foundations._factory.interfaces import DatabaseT
from examples.foundations._factory.services import DataService

# ============================================================================
# Public API
# ============================================================================


def _create_postgres_database(config: Inject[PostgresConfig]) -> Database:
    """Factory for PostgreSQL database."""
    return PostgresDatabase(config)


def _create_mysql_database(config: Inject[MySQLConfig]) -> Database:
    """Factory for MySQL database."""
    return MySQLDatabase(config)


def _create_database_injector(
    config_type: Type[ConfigT],
    database_type: Type[DatabaseT],
) -> Injector:
    """Factory helper to create injector with specific database implementation.

    This eliminates code duplication and demonstrates clean configuration patterns.

    Returns:
        Injector: Injector configured with the requested database implementation.

    Notes:
        Private helper.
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
