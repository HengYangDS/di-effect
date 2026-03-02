"""Provider functions for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.markers.injection import Inject
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.foundations._injector_providers.services import Cache
from examples.foundations._injector_providers.services import ConnectionPool
from examples.foundations._injector_providers.services import DatabaseConfig
from examples.foundations._injector_providers.services import DatabaseConnection

# ============================================================================
# Public API
# ============================================================================


def provide_database_config() -> DatabaseConfig:
    """Provider function for DatabaseConfig.

    This is a simple provider that returns a configured instance. In real applications, this might
    read from environment variables or configuration files.

    Returns:
        DatabaseConfig: Configured database settings.
    """
    _output().info('provider_database_config')
    host = get_env('DI_EFFECT_EXAMPLE_DB_HOST', default=resolve_default_host())
    port = get_env_int('DI_EFFECT_EXAMPLE_DB_PORT', default=5432)
    database = get_env('DI_EFFECT_EXAMPLE_DB_NAME', default='production_db')
    return DatabaseConfig(host=host, port=port, database=database)


def provide_database_connection(config: Inject[DatabaseConfig]) -> DatabaseConnection:
    """Provider function for DatabaseConnection.

    This provider has dependencies (config) that will be injected. The connection is created lazily
    when first requested.

    Returns:
        DatabaseConnection: Initialized database connection.
    """
    _output().info('provider_database_connection')
    conn = DatabaseConnection(config)
    conn.connect()
    return conn


def provide_cache() -> Cache:
    """Provider function for Cache.

    This provider creates a cache with custom configuration.

    Returns:
        Cache: Configured cache instance.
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
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.injector_providers')
