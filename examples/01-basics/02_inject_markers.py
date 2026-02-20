"""Example 02: Inject Markers for Automatic Wiring.

Demonstrates how Inject[T] markers enable automatic dependency resolution.

Run: python -m examples.01-basics.02_inject_markers
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

# ============================================================================
# Services Definition
# ============================================================================


class Config:
    """Application configuration."""

    def __init__(self) -> None:
        self.db_host = 'localhost'
        self.db_port = 5432
        print('[Config] Initialized')


class Database:
    """Database service with config dependency."""

    def __init__(self, config: Inject[Config]) -> None:
        self.config = config
        print(f'[Database] Connected to {config.db_host}:{config.db_port}')

    def query(self, sql: str) -> str:
        """Execute a SQL query."""
        return f'[DB@{self.config.db_host}] Result: {sql}'


class Cache:
    """Cache service."""

    def __init__(self) -> None:
        self.data = {}
        print('[Cache] Initialized')

    def get(self, key: str) -> str:
        """Get value from cache."""
        return self.data.get(key, '[Cache Miss]')


class UserService:
    """User service with multiple dependencies."""

    def __init__(self, database: Inject[Database], cache: Inject[Cache]) -> None:
        self.database = database
        self.cache = cache
        print('[UserService] Initialized with Database and Cache')

    def get_user(self, user_id: int) -> dict:
        """Get user with cache-aside pattern."""
        cache_key = f'user:{user_id}'
        cached = self.cache.get(cache_key)

        if cached != '[Cache Miss]':
            return {'id': user_id, 'source': 'cache', 'data': cached}

        result = self.database.query(f'SELECT * FROM users WHERE id={user_id}')
        return {'id': user_id, 'source': 'database', 'data': result}


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run the Inject markers example."""
    print('=' * 70)
    print('Example 02: Inject Markers for Automatic Wiring')
    print('=' * 70)
    print()

    # Create injector
    print('Creating Injector and registering services...')
    print()
    injector = Injector()

    # Register services - notice the simple registration
    injector.register(Config)
    injector.register(Database)
    injector.register(Cache)
    injector.register(UserService)
    print()

    # Resolve UserService - dependencies are automatically resolved!
    print('Resolving UserService (dependencies auto-wired)...')
    print()
    user_service = injector.resolve(UserService)
    print()

    # Use the service
    print('Using UserService:')
    user = user_service.get_user(456)
    print(f'  Result: {user}')
    print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - Inject[T] markers enable automatic dependency resolution')
    print('  - No manual factory functions needed')
    print('  - Dependencies are resolved recursively (Config -> Database -> UserService)')
    print('  - Much cleaner and more maintainable than manual wiring')
    print('=' * 70)


if __name__ == '__main__':
    main()
