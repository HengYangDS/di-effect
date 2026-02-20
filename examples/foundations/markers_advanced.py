"""Advanced Dependency Markers - Param, Value, ConfigKey.

Demonstrates the different types of dependency markers beyond Inject[T]:
- Inject[T]: Type-based dependency injection
- Param[T]: Runtime parameter (not injected, passed at call time)
- Value[str]: Named value resolution (by parameter name)
- ConfigKey[str]: Configuration value (with "config." prefix)

Run: python -m examples.foundations.markers_advanced
"""

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.keys import ConfigKey
from di_effect_core.markers.keys import Param
from di_effect_core.markers.keys import Value

# ============================================================================
# Services
# ============================================================================


class Database:
    """Database service."""

    def __init__(
        self,
        host: Value[str],  # Resolved by name "host"
        port: Value[int],  # Resolved by name "port"
        max_connections: ConfigKey[int],  # Resolved as "config.max_connections"
    ) -> None:
        self.host = host
        self.port = port
        self.max_connections = max_connections
        print(f'[Database] Initialized: {host}:{port} (max_conn={max_connections})')


class Repository:
    """Repository with mixed markers."""

    def __init__(
        self,
        db: Inject[Database],  # Type-based DI
        table_name: Param[str],  # Runtime parameter
        timeout: Value[int],  # Named value
    ) -> None:
        self.db = db
        self.table_name = table_name
        self.timeout = timeout

    def query(self, sql: str) -> str:
        """Execute query."""
        return f'[{self.table_name}] {sql} (timeout={self.timeout}s)'


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate advanced dependency markers."""
    print('=' * 70)
    print('Advanced Dependency Markers')
    print('=' * 70)
    print()

    # Create injector
    injector = Injector()

    # Register services
    injector.register(Database)
    injector.register(Repository)

    # Provide named values (for Value[T] markers)
    injector.provide_value('host', 'localhost')
    injector.provide_value('port', 5432)
    injector.provide_value('timeout', 30)

    # Provide config values (for ConfigKey[T] markers)
    injector.provide_value('config.max_connections', 100)

    print('Step 1: Resolve Database (uses Value and ConfigKey)')
    db = injector.resolve(Database)
    print(f'  Resolved: {db}')
    print(f'  Host: {db.host}, Port: {db.port}')
    print()

    print('Step 2: Resolve Repository with runtime parameter')
    print('  Note: Param[T] must be provided at resolution time')
    repo = injector.resolve(Repository, table_name='users')
    print(f'  Resolved: {repo}')
    print()

    print('Step 3: Use the repository')
    result = repo.query('SELECT * FROM users WHERE id = 1')
    print(f'  Query result: {result}')
    print()

    print('=' * 70)
    print('Marker Types Summary:')
    print('=' * 70)
    print('  Inject[T]:    Type-based DI (resolved by type)')
    print('  Param[T]:     Runtime parameter (passed at resolve time)')
    print('  Value[str]:   Named value (resolved by parameter name)')
    print('  ConfigKey[str]: Config value (resolved with "config." prefix)')
    print('=' * 70)


if __name__ == '__main__':
    main()
