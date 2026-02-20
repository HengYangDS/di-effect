"""Example 03: SINGLETON Scope.

Demonstrates SINGLETON scope for shared instances.

Run: python -m examples.01-basics.03_scopes_singleton
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Services Definition
# ============================================================================


class ApplicationConfig:
    """Application configuration (should be singleton)."""

    _instance_count = 0

    def __init__(self) -> None:
        ApplicationConfig._instance_count += 1
        self.instance_id = ApplicationConfig._instance_count
        self.app_name = 'MyApp'
        self.version = '1.0.0'
        print(f'[Config #{self.instance_id}] Initialized')


class ConnectionPool:
    """Database connection pool (should be singleton)."""

    _instance_count = 0

    def __init__(self, config: Inject[ApplicationConfig]) -> None:
        ConnectionPool._instance_count += 1
        self.instance_id = ConnectionPool._instance_count
        self.config = config
        self.max_connections = 10
        print(f'[Pool #{self.instance_id}] Created for {config.app_name}')

    def get_connection(self) -> str:
        """Get a connection from pool."""
        return f'Connection from pool #{self.instance_id}'


class UserRepository:
    """User repository using connection pool."""

    def __init__(self, pool: Inject[ConnectionPool]) -> None:
        self.pool = pool
        print(f'[UserRepo] Using pool #{pool.instance_id}')

    def find_user(self, user_id: int) -> dict:
        """Find user by ID."""
        conn = self.pool.get_connection()
        return {'id': user_id, 'connection': conn}


class ProductRepository:
    """Product repository using connection pool."""

    def __init__(self, pool: Inject[ConnectionPool]) -> None:
        self.pool = pool
        print(f'[ProductRepo] Using pool #{pool.instance_id}')

    def find_product(self, product_id: int) -> dict:
        """Find product by ID."""
        conn = self.pool.get_connection()
        return {'id': product_id, 'connection': conn}


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run the SINGLETON scope example."""
    print('=' * 70)
    print('Example 03: SINGLETON Scope')
    print('=' * 70)
    print()

    injector = Injector()

    # Register singletons
    print('Registering services with SINGLETON scope...')
    injector.register(ApplicationConfig, scope=Scope.SINGLETON)
    injector.register(ConnectionPool, scope=Scope.SINGLETON)
    injector.register(UserRepository)  # Default is TRANSIENT
    injector.register(ProductRepository)  # Default is TRANSIENT
    print()

    # Resolve multiple times
    print('Resolving ApplicationConfig twice:')
    config1 = injector.resolve(ApplicationConfig)
    config2 = injector.resolve(ApplicationConfig)
    print(
        f'  Same instance? {config1 is config2} (config1.id={config1.instance_id}, config2.id={config2.instance_id})'
    )
    print()

    print('Resolving ConnectionPool twice:')
    pool1 = injector.resolve(ConnectionPool)
    pool2 = injector.resolve(ConnectionPool)
    print(
        f'  Same instance? {pool1 is pool2} (pool1.id={pool1.instance_id}, pool2.id={pool2.instance_id})'
    )
    print()

    print('Creating two repositories (they share the same pool):')
    user_repo = injector.resolve(UserRepository)
    product_repo = injector.resolve(ProductRepository)
    print(f'  Both use pool #{user_repo.pool.instance_id}')
    print(f'  Same pool? {user_repo.pool is product_repo.pool}')
    print()

    # Use the repositories
    print('Using repositories:')
    user = user_repo.find_user(123)
    product = product_repo.find_product(456)
    print(f'  User: {user}')
    print(f'  Product: {product}')
    print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - SINGLETON scope creates ONE shared instance')
    print('  - Perfect for: config, connection pools, caches')
    print('  - All dependents share the same singleton instance')
    print('  - Improves performance and reduces resource usage')
    print('=' * 70)


if __name__ == '__main__':
    main()
