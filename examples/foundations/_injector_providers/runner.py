"""Runner for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.foundations._injector_providers.providers import provide_cache
from examples.foundations._injector_providers.providers import provide_connection_pool
from examples.foundations._injector_providers.providers import provide_database_config
from examples.foundations._injector_providers.providers import provide_database_connection
from examples.foundations._injector_providers.services import Cache
from examples.foundations._injector_providers.services import ConnectionPool
from examples.foundations._injector_providers.services import DatabaseConfig
from examples.foundations._injector_providers.services import DatabaseConnection
from examples.foundations._injector_providers.services import DataService

# ============================================================================
# Public API
# ============================================================================


def run_injector_providers_demo() -> int:
    """Demonstrate provider pattern."""
    output = ConsoleOutput('di-effect.examples.injector_providers')
    output.section('Injector Providers - Factory Functions')
    output.blank()

    output.section('Example 1: Basic provider registration', char='-')

    injector = (
        Injector()
        .register(DatabaseConfig, factory=provide_database_config, scope=Scope.SINGLETON)
        .register(DatabaseConnection, factory=provide_database_connection, scope=Scope.SINGLETON)
        .register(Cache, factory=provide_cache, scope=Scope.SINGLETON)
        .register(DataService, scope=Scope.SINGLETON)
    )

    output.info('Registered 3 providers + 1 service')
    output.blank()

    output.info('First resolution of DataService:')
    service1 = injector.resolve(DataService)
    output.kv('Got service', service1)
    output.blank()

    output.info('Second resolution of DataService:')
    service2 = injector.resolve(DataService)
    output.kv('Got service', service2)
    output.kv('Same instance', service1 is service2)
    output.blank()

    output.section('Example 2: Using service with providers', char='-')

    service = injector.resolve(DataService)
    output.info('First query (cache miss):')
    result1 = service.get_data('user:123')
    output.kv('Result', result1)
    output.blank()

    output.info('Second query (cache hit):')
    result2 = service.get_data('user:123')
    output.kv('Result', result2)
    output.blank()

    output.section('Example 3: TRANSIENT provider (new instance each time)', char='-')

    injector_transient = Injector().register(Cache, factory=provide_cache, scope=Scope.TRANSIENT)

    cache1 = injector_transient.resolve(Cache)
    cache2 = injector_transient.resolve(Cache)

    output.kv('First cache', cache1)
    output.kv('Second cache', cache2)
    output.kv('Same instance', cache1 is cache2)
    output.blank()

    output.section('Example 4: Provider chains (provider depends on provider)', char='-')

    injector_chain = (
        Injector()
        .register(DatabaseConfig, factory=provide_database_config, scope=Scope.SINGLETON)
        .register(ConnectionPool, factory=provide_connection_pool, scope=Scope.SINGLETON)
    )

    output.info('Resolving ConnectionPool (will trigger DatabaseConfig provider):')
    pool = injector_chain.resolve(ConnectionPool)
    output.info(
        'Pool: {0}:{1} with {2} connections'.format(
            pool.host,
            pool.port,
            pool.max_connections,
        )
    )
    output.blank()

    output.section('Key Takeaways')
    output.info('1. Providers are factory functions that create instances')
    output.info('2. Use register(Type, factory=provider_fn) for lazy initialization')
    output.info('3. Providers can have dependencies (Inject[T])')
    output.info('4. Provider chains: provider can depend on other providers')
    output.info('5. Providers are called lazily when first needed')
    output.info('6. SINGLETON providers are called once, TRANSIENT every time')
    output.info('7. Providers enable configuration-based object creation')
    return 0
