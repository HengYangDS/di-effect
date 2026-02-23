"""Tools Layer: Factory Pattern with DI.

Architecture Layer: Tools (Composition Utilities)
Pattern: Factory pattern combined with dependency injection
Reference: ADR-012 (DI boundaries)

Run: python -m examples.foundations.factory
"""

# ============================================================================
# Imports
# ============================================================================

from examples.foundations._factory.factories import _create_database_injector
from examples.foundations._factory.factories import _create_mysql_database
from examples.foundations._factory.factories import _create_postgres_database
from examples.foundations._factory.implementations import MySQLConfig
from examples.foundations._factory.implementations import MySQLDatabase
from examples.foundations._factory.implementations import PostgresConfig
from examples.foundations._factory.implementations import PostgresDatabase
from examples.foundations._factory.interfaces import ConfigT
from examples.foundations._factory.interfaces import Database
from examples.foundations._factory.interfaces import DatabaseConfig
from examples.foundations._factory.interfaces import DatabaseT
from examples.foundations._factory.runner import run_factory_demo
from examples.foundations._factory.services import DataService

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ConfigT',
    'DataService',
    'Database',
    'DatabaseConfig',
    'DatabaseT',
    'MySQLConfig',
    'MySQLDatabase',
    'PostgresConfig',
    'PostgresDatabase',
    '_create_database_injector',
    '_create_mysql_database',
    '_create_postgres_database',
    'run_factory_demo',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate factory pattern with DI."""
    return run_factory_demo()


if __name__ == '__main__':
    raise SystemExit(main())
