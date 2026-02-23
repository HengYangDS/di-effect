"""Runner for the injector providers example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

from examples.foundations._injector_providers.providers import provide_cache
from examples.foundations._injector_providers.providers import provide_connection_pool
from examples.foundations._injector_providers.providers import provide_database_config
from examples.foundations._injector_providers.providers import provide_database_connection
from examples.foundations._injector_providers.services import Cache
from examples.foundations._injector_providers.services import ConnectionPool
from examples.foundations._injector_providers.services import DataService
from examples.foundations._injector_providers.services import DatabaseConfig
from examples.foundations._injector_providers.services import DatabaseConnection

# ============================================================================
# Public API
# ============================================================================


def run_injector_providers_demo() -> int:
    """Demonstrate provider pattern."""
    print('=' * 70)
    print('Injector Providers - Factory Functions')
    print('=' * 70)
    print()

    print('[Example 1] Basic provider registration')
    print('-' * 70)

    injector = (
        Injector()
        .register(DatabaseConfig, factory=provide_database_config, scope=Scope.SINGLETON)
        .register(DatabaseConnection, factory=provide_database_connection, scope=Scope.SINGLETON)
        .register(Cache, factory=provide_cache, scope=Scope.SINGLETON)
        .register(DataService, scope=Scope.SINGLETON)
    )

    print('  Registered 3 providers + 1 service')
    print()

    print('  First resolution of DataService:')
    service1 = injector.resolve(DataService)
    print(f'  Got service: {service1}')
    print()

    print('  Second resolution of DataService:')
    service2 = injector.resolve(DataService)
    print(f'  Got service: {service2}')
    print(f'  Same instance? {service1 is service2}')
    print()

    print('[Example 2] Using service with providers')
    print('-' * 70)

    service = injector.resolve(DataService)
    print('  First query (cache miss):')
    result1 = service.get_data('user:123')
    print(f'    Result: {result1}')
    print()

    print('  Second query (cache hit):')
    result2 = service.get_data('user:123')
    print(f'    Result: {result2}')
    print()

    print('[Example 3] TRANSIENT provider (new instance each time)')
    print('-' * 70)

    injector_transient = Injector().register(Cache, factory=provide_cache, scope=Scope.TRANSIENT)

    cache1 = injector_transient.resolve(Cache)
    cache2 = injector_transient.resolve(Cache)

    print(f'  First cache: {cache1}')
    print(f'  Second cache: {cache2}')
    print(f'  Same instance? {cache1 is cache2}')
    print()

    print('[Example 4] Provider chains (provider depends on provider)')
    print('-' * 70)

    injector_chain = (
        Injector()
        .register(DatabaseConfig, factory=provide_database_config, scope=Scope.SINGLETON)
        .register(ConnectionPool, factory=provide_connection_pool, scope=Scope.SINGLETON)
    )

    print('  Resolving ConnectionPool (will trigger DatabaseConfig provider):')
    pool = injector_chain.resolve(ConnectionPool)
    print(f'  Pool: {pool.host}:{pool.port} with {pool.max_connections} connections')
    print()

    print('=' * 70)
    print('Key Takeaways:')
    print('  1. Providers are factory functions that create instances')
    print('  2. Use register(Type, factory=provider_fn) for lazy initialization')
    print('  3. Providers can have dependencies (Inject[T])')
    print('  4. Provider chains: provider can depend on other providers')
    print('  5. Providers are called lazily when first needed')
    print('  6. SINGLETON providers are called once, TRANSIENT every time')
    print('  7. Providers enable configuration-based object creation')
    print('=' * 70)
    return 0
