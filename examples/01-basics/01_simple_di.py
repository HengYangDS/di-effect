"""Example 01: Simple Dependency Injection.

Demonstrates the most basic DI setup without markers.

Run: python -m examples.01-basics.01_simple_di
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector

# ============================================================================
# Services Definition
# ============================================================================


class Database:
    """Simple database service."""

    def query(self, sql: str) -> str:
        """Execute a SQL query."""
        return f'[DB] Executing: {sql}'


class UserRepository:
    """Repository for user data."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def find_by_id(self, user_id: int) -> dict:
        """Find user by ID."""
        result = self.database.query(f'SELECT * FROM users WHERE id={user_id}')
        return {'id': user_id, 'data': result}


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run the simple DI example."""
    print('=' * 70)
    print('Example 01: Simple Dependency Injection')
    print('=' * 70)
    print()

    # Step 1: Create injector
    print('Step 1: Create Injector')
    injector = Injector()
    print('  [OK] Injector created')
    print()

    # Step 2: Register services
    print('Step 2: Register services')
    # Manual factory registration
    injector.register(Database, lambda: Database())
    print('  [OK] Database registered')

    injector.register(UserRepository, lambda: UserRepository(injector.resolve(Database)))
    print('  [OK] UserRepository registered')
    print()

    # Step 3: Resolve and use
    print('Step 3: Resolve and use services')
    repo = injector.resolve(UserRepository)
    print(f'  [OK] Resolved: {repo}')
    print()

    user = repo.find_by_id(123)
    print(f'  Result: {user}')
    print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - Injector manages service creation')
    print('  - Services are registered with factory functions')
    print('  - Dependencies are resolved manually in factories')
    print('  - This is verbose - next examples show better ways!')
    print('=' * 70)


if __name__ == '__main__':
    main()
