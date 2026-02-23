"""Provider functions for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.markers.injection import Inject
from examples._shared.output import ExampleOutput
from examples.foundations._injector_providers.services import Cache
from examples.foundations._injector_providers.services import ConnectionPool
from examples.foundations._injector_providers.services import DatabaseConfig
from examples.foundations._injector_providers.services import DatabaseConnection

# ============================================================================
# Public API
# ============================================================================


def provide_database_config() -> DatabaseConfig:
    """
    Provider function for DatabaseConfig.

    This is a simple provider that returns a configured instance.
    In real applications, this might read from environment variables
    or configuration files.
    """
    _output().info('provider_database_config')
    return DatabaseConfig(
        host='localhost',
        port=5432,
        database='production_db',
    )


def provide_database_connection(config: Inject[DatabaseConfig]) -> DatabaseConnection:
    """
    Provider function for DatabaseConnection.

    This provider has dependencies (config) that will be injected.
    The connection is created lazily when first requested.
    """
    _output().info('provider_database_connection')
    conn = DatabaseConnection(config)
    conn.connect()
    return conn


def provide_cache() -> Cache:
    """
    Provider function for Cache.

    This provider creates a cache with custom configuration.
    """
    _output().info('provider_cache')
    return Cache(max_size=500)


def provide_connection_pool(config: Inject[DatabaseConfig]) -> ConnectionPool:
    """Provider that depends on another provider (DatabaseConfig)."""
    return ConnectionPool(
        host=config.host,
        port=config.port,
        max_connections=10,
    )


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ExampleOutput:
    return ExampleOutput('di-effect.examples.injector_providers')
