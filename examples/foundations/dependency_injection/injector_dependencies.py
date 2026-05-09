"""Contracts Layer: Injector Contract - Service Registration.

Demonstrates DI graph construction with Inject[T] markers.

Architecture Layer: Runtime Contracts
Contract: Injector - dependency graph resolution
Reference: ADR-010, ADR-012

Run: di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_dependencies
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from examples._runtime.output import example_output

# ============================================================================
# Private Helpers
# ============================================================================


class _Config:
    """Configuration service."""

    def __init__(self) -> None:
        """Initialize configuration values."""
        default_host = resolve_default_host()
        self.db_url = get_env(
            'DI_EFFECT_EXAMPLE_DB_URL',
            default=f'postgresql://{default_host}/mydb',
        )
        example_output(
            'di-effect.examples.foundations.dependency_injection.injector_dependencies'
        ).info('[Config] Initialized')


class _Database:
    """Database service with Config dependency."""

    def __init__(self, config: Inject[_Config]) -> None:
        """Initialize database service."""
        self.config = config
        example_output(
            'di-effect.examples.foundations.dependency_injection.injector_dependencies'
        ).info('[Database] Connected to {db_url}', db_url=config.db_url)

    def query(self, sql: str) -> str:
        """Execute query."""
        return f'[DB] Result: {sql}'


class _UserRepository:
    """Repository with Database dependency."""

    def __init__(self, db: Inject[_Database]) -> None:
        """Initialize repository with database dependency."""
        self.db = db
        example_output(
            'di-effect.examples.foundations.dependency_injection.injector_dependencies'
        ).info('[UserRepository] Initialized')

    def find_user(self, user_id: int) -> dict:
        """Find user by ID."""
        sql = append_where_clause(
            build_select_sql('users', ['*']),
            [build_where_equal('id', placeholder=str(user_id))],
        )
        result = self.db.query(sql)
        return {'id': user_id, 'data': result}


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Injector contract."""
    output = example_output(
        'di-effect.examples.foundations.dependency_injection.injector_dependencies'
    )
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
    injector.register(_Config)
    injector.register(_Database)
    injector.register(_UserRepository)
    output.info('[OK] Services registered')
    output.blank()

    # Step 3: Resolve with automatic wiring
    output.section('Step 3: Resolve UserRepository', char='-')
    output.info('Dependencies resolved automatically:')
    output.info('UserRepository <- Database <- Config')
    repo = injector.resolve(_UserRepository)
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


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    main()
