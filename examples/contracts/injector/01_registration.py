"""Contracts Layer: Injector Contract - Service Registration.

Demonstrates DI graph construction with Inject[T] markers.

Architecture Layer: Fa (Runtime Contracts)
Contract: Injector - dependency graph resolution
Reference: ADR-010, ADR-012

Run: python -m examples.contracts.04_injector.01_registration
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

# ============================================================================
# Services
# ============================================================================


class Config:
    """Configuration service."""

    def __init__(self) -> None:
        self.db_url = 'postgresql://localhost/mydb'
        print('[Config] Initialized')


class Database:
    """Database service with Config dependency."""

    def __init__(self, config: Inject[Config]) -> None:
        self.config = config
        print(f'[Database] Connected to {config.db_url}')

    def query(self, sql: str) -> str:
        """Execute query."""
        return f'[DB] Result: {sql}'


class UserRepository:
    """Repository with Database dependency."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
        print('[UserRepository] Initialized')

    def find_user(self, user_id: int) -> dict:
        """Find user by ID."""
        result = self.db.query(f'SELECT * FROM users WHERE id={user_id}')
        return {'id': user_id, 'data': result}


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Injector contract."""
    print('=' * 70)
    print('Contracts Layer: Injector Contract - Service Registration')
    print('=' * 70)
    print()
    print('Contract: Injector resolves dependency graphs with Inject[T]')
    print('Reference: ADR-010 (Concurrency), ADR-012 (DI boundaries)')
    print()

    # Step 1: Create injector
    print('Step 1: Create Injector')
    injector = Injector()
    print('  [OK] Injector created')
    print()

    # Step 2: Register services
    print('Step 2: Register services with Inject[T] markers')
    print('  Notice: No manual factory functions needed')
    injector.register(Config)
    injector.register(Database)
    injector.register(UserRepository)
    print('  [OK] Services registered')
    print()

    # Step 3: Resolve with automatic wiring
    print('Step 3: Resolve UserRepository')
    print('  Dependencies resolved automatically:')
    print('  UserRepository <- Database <- Config')
    print()
    repo = injector.resolve(UserRepository)
    print()

    # Step 4: Use resolved service
    print('Step 4: Use resolved service')
    user = repo.find_user(123)
    print(f'  Result: {user}')
    print()

    print('=' * 70)
    print('[OK] Injector contract demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - Injector manages dependency graph')
    print('  - Inject[T] markers enable automatic wiring')
    print('  - Dependencies resolved recursively')
    print('  - No manual factory functions required')
    print()
    print('Next: 02_scopes.py for SINGLETON/TRANSIENT')
    print('=' * 70)


if __name__ == '__main__':
    main()
