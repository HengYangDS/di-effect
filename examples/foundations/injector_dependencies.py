"""Contracts Layer: Injector Contract - Service Registration.

Demonstrates DI graph construction with Inject[T] markers.

Architecture Layer: Fa (Runtime Contracts)
Contract: Injector - dependency graph resolution
Reference: ADR-010, ADR-012

Run: python -m examples.foundations.injector_dependencies
"""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.injector import Injector
from di_effect_core.markers.injection import Inject
from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_select_sql
from di_effect_adapters.db.sql_builder import build_where_equal
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


class Config:
    """Configuration service."""

    def __init__(self) -> None:
        """Initialize configuration values."""
        default_host = resolve_default_host()
        self.db_url = get_env(
            'DI_EFFECT_EXAMPLE_DB_URL',
            default=f'postgresql://{default_host}/mydb',
        )
        _output().info('[Config] Initialized')


class Database:
    """Database service with Config dependency."""

    def __init__(self, config: Inject[Config]) -> None:
        """Initialize database service."""
        self.config = config
        _output().info('[Database] Connected to {db_url}', db_url=config.db_url)

    def query(self, sql: str) -> str:
        """Execute query."""
        return f'[DB] Result: {sql}'


class UserRepository:
    """Repository with Database dependency."""

    def __init__(self, db: Inject[Database]) -> None:
        """Initialize repository with database dependency."""
        self.db = db
        _output().info('[UserRepository] Initialized')

    def find_user(self, user_id: int) -> dict:
        """Find user by ID."""
        sql = append_where_clause(
            build_select_sql('users', ['*']),
            [build_where_equal('id', placeholder=str(user_id))],
        )
        result = self.db.query(sql)
        return {'id': user_id, 'data': result}


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.injector_dependencies')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Injector contract."""
    output = _output()
    output.section('Contracts Layer: Injector Contract - Service Registration')
    output.blank()
    output.info('Contract: Injector resolves dependency graphs with Inject[T]')
    output.info('Reference: ADR-010 (Concurrency), ADR-012 (DI boundaries)')
    output.blank()

    # Step 1: Create injector
    output.section('Step 1: Create Injector', char='-')
    injector = Injector()
    output.info('[OK] Injector created')
    output.blank()

    # Step 2: Register services
    output.section('Step 2: Register services with Inject[T] markers', char='-')
    output.info('Notice: No manual factory functions needed')
    injector.register(Config)
    injector.register(Database)
    injector.register(UserRepository)
    output.info('[OK] Services registered')
    output.blank()

    # Step 3: Resolve with automatic wiring
    output.section('Step 3: Resolve UserRepository', char='-')
    output.info('Dependencies resolved automatically:')
    output.info('UserRepository <- Database <- Config')
    repo = injector.resolve(UserRepository)
    output.info('[OK] Resolved: {repo}', repo=repo)
    output.blank()

    # Step 4: Use resolved service
    output.section('Step 4: Use resolved service', char='-')
    user = repo.find_user(123)
    output.kv('Result', user)
    output.blank()

    output.section('[OK] Injector contract demonstrated')
    output.blank()
    output.section('Key Contract Points')
    output.info('Injector manages dependency graph')
    output.info('Inject[T] markers enable automatic wiring')
    output.info('Dependencies resolved recursively')
    output.info('No manual factory functions required')
    output.blank()
    output.info('Next: scopes.py for SINGLETON/TRANSIENT')
    output.section('End')


if __name__ == '__main__':
    main()
