"""Advanced Dependency Markers - Param, Value, ConfigKey.

Demonstrates the different types of dependency markers beyond Inject[T]:
- Inject[T]: Type-based dependency injection
- Param[T]: Runtime parameter (not injected, passed at call time)
- Value[str]: Named value resolution (by parameter name)
- ConfigKey[str]: Configuration value (with "config." prefix)

Run: python -m examples.foundations.markers_advanced
"""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.injector import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.keys import ConfigKey
from di_effect_core.markers.keys import Param
from di_effect_core.markers.keys import Value
from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_select_sql
from di_effect_adapters.db.sql_builder import build_where_equal
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


class Database:
    """Database service."""

    def __init__(
        self,
        host: Value[str],  # Resolved by name "host"
        port: Value[int],  # Resolved by name "port"
        max_connections: ConfigKey[int],  # Resolved as "config.max_connections"
    ) -> None:
        """Initialize database service."""
        self.host = host
        self.port = port
        self.max_connections = max_connections
        _output().info(
            '[Database] Initialized: {host}:{port} (max_conn={max_conn})',
            host=host,
            port=port,
            max_conn=max_connections,
        )


class Repository:
    """Repository with mixed markers."""

    def __init__(
        self,
        db: Inject[Database],  # Type-based DI
        table_name: Param[str],  # Runtime parameter
        timeout: Value[int],  # Named value
    ) -> None:
        """Initialize repository dependencies."""
        self.db = db
        self.table_name = table_name
        self.timeout = timeout

    def query(self, sql: str) -> str:
        """Execute query."""
        return f'[{self.table_name}] {sql} (timeout={self.timeout}s)'


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.markers_advanced')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate advanced dependency markers."""
    output = _output()
    output.section('Advanced Dependency Markers')
    output.blank()

    # Create injector
    injector = Injector()

    # Register services
    injector.register(Database)
    injector.register(Repository)

    # Provide named values (for Value[T] markers)
    injector.provide_value(
        'host',
        get_env('DI_EFFECT_EXAMPLE_DB_HOST', default=resolve_default_host()),
    )
    injector.provide_value('port', get_env_int('DI_EFFECT_EXAMPLE_DB_PORT', default=5432))
    injector.provide_value('timeout', get_env_int('DI_EFFECT_EXAMPLE_DB_TIMEOUT', default=30))

    # Provide config values (for ConfigKey[T] markers)
    injector.provide_value('config.max_connections', 100)

    output.section('Step 1: Resolve Database (uses Value and ConfigKey)', char='-')
    db = injector.resolve(Database)
    output.info('Resolved: {db}', db=db)
    output.info('Host: {host}, Port: {port}', host=db.host, port=db.port)
    output.blank()

    output.section('Step 2: Resolve Repository with runtime parameter', char='-')
    output.info('Note: Param[T] must be provided at resolution time')
    repo = injector.resolve(Repository, table_name='users')
    output.info('Resolved: {repo}', repo=repo)
    output.blank()

    output.section('Step 3: Use the repository', char='-')
    sql = append_where_clause(
        build_select_sql('users', ['*']),
        [build_where_equal('id', placeholder='1')],
    )
    result = repo.query(sql)
    output.info('Query result: {result}', result=result)
    output.blank()

    output.section('Marker Types Summary')
    output.info('Inject[T]: Type-based DI (resolved by type)')
    output.info('Param[T]: Runtime parameter (passed at resolve time)')
    output.info('Value[str]: Named value (resolved by parameter name)')
    output.info('ConfigKey[str]: Config value (resolved with "config." prefix)')
    output.section('End')


if __name__ == '__main__':
    main()
