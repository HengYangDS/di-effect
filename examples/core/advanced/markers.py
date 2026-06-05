"""Core advanced dependency marker example.

Responsibility:
    Demonstrate ``Inject[T]``, ``Param[T]``, ``Value[T]``, and ``ConfigKey[T]`` markers.
Usage:
    Run with ``di-effect repo workflow examples --example examples.core.advanced.markers``.
Boundary:
    Core marker resolution only; configuration values remain local example inputs.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.markers.values import ConfigKey
from di_effect_core.markers.values import Value
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int
from examples._runtime.output import example_output

# ============================================================================
# Public API
# ============================================================================


def _database_host() -> str:
    """Return the example database host value."""
    return get_env('DI_EFFECT_EXAMPLE_DB_HOST', default=resolve_default_host())


def _database_port() -> int:
    """Return the example database port value."""
    return get_env_int('DI_EFFECT_EXAMPLE_DB_PORT', default=5432)


def _query_timeout() -> int:
    """Return the example query timeout value."""
    return get_env_int('DI_EFFECT_EXAMPLE_DB_TIMEOUT', default=30)


def _max_connections() -> int:
    """Return the example config value."""
    return 100


class Database:
    """Database service."""

    def __init__(
        self,
        host: Value[str],
        port: Value[int],
        max_connections: ConfigKey[int],
    ) -> None:
        """Initialize the service from named value and config markers."""
        self.host = host
        self.port = port
        self.max_connections = max_connections
        example_output('di-effect.examples.core.advanced.markers').info(
            '[Database] Initialized: {host}:{port} (max_conn={max_conn})',
            host=self.host,
            port=self.port,
            max_conn=self.max_connections,
        )


class Repository:
    """Repository with mixed markers."""

    def __init__(self, db: Inject[Database], timeout: Value[int]) -> None:
        """Initialize the repository from injected service and named value markers."""
        self.db = db
        self.timeout = timeout

    def query(self, table_name: str, sql: str) -> str:
        """Execute query."""
        return f'[{table_name}] {sql} (timeout={self.timeout}s)'


def query_users(repo: Inject[Repository], table_name: Param[str]) -> Result[str, str]:
    """Run a repository query with a runtime table parameter."""
    sql = append_where_clause(
        build_select_sql(table_name, ['*']),
        [build_where_equal('id', placeholder='1')],
    )
    return Success(value=repo.query(table_name, sql))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate advanced dependency markers."""
    output = example_output('di-effect.examples.core.advanced.markers')
    output.section('Advanced Dependency Markers')
    output.blank()

    # Create injector
    injector = Injector()

    # Register services
    injector.register(Database)
    injector.register(Repository)

    # Register named value providers for Value[T] and ConfigKey[T] markers.
    injector.register(NameKey('host'), factory=_database_host)
    injector.register(NameKey('port'), factory=_database_port)
    injector.register(NameKey('timeout'), factory=_query_timeout)
    injector.register(NameKey('config.max_connections'), factory=_max_connections)

    output.section('Step 1: Resolve Database (uses Value and ConfigKey)', char='-')
    db = injector.resolve(Database)
    output.info('Resolved: {db}', db=db)
    output.info('Host: {host}, Port: {port}', host=db.host, port=db.port)
    output.blank()

    output.section('Step 2: Resolve Repository (uses Inject and Value)', char='-')
    repo = injector.resolve(Repository)
    output.info('Resolved: {repo}', repo=repo)
    output.blank()

    output.section('Step 3: Run computation with Param override', char='-')
    output.info('Note: Param[T] values are supplied through injector.run overrides')
    result = injector.run(query_users, table_name='users')
    output.info('Query result: {result}', result=result.unwrap())
    output.blank()

    output.section('Marker Types Summary')
    output.info('Inject[T]: Type-based DI (resolved by type)')
    output.info('Param[T]: Runtime parameter (passed through run overrides)')
    output.info('Value[str]: Named value (resolved by parameter name)')
    output.info('ConfigKey[T]: Config value (resolved with "config." prefix)')
    output.section('End')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
