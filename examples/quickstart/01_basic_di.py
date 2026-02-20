"""
Example 1: Basic Dependency Injection

This example demonstrates the core concepts of dependency injection in di-effect:
- Service definition
- Dependency markers (Inject[T])
- Service registration
- Service resolution
"""

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

# ============================================================================
# Services Definition
# ============================================================================


class Database:
    """Simple database service."""

    def query(self, sql: str) -> str:
        """Execute a query."""
        print(f'[Database] Executing: {sql}')
        return f'Result for: {sql}'


class UserRepository:
    """Repository for user data access."""

    def __init__(self, db: Inject[Database]):
        """
        Constructor with dependency injection.

        Note: Use Inject[T] marker to tell the injector this is a dependency.
        """
        self.db = db

    def find_by_id(self, user_id: int) -> dict:
        """Find user by ID."""
        result = self.db.query(f'SELECT * FROM users WHERE id={user_id}')
        return {'id': user_id, 'data': result}


class UserService:
    """Business logic for users."""

    def __init__(self, repo: Inject[UserRepository]):
        """Constructor with injected repository."""
        self.repo = repo

    def get_user(self, user_id: int) -> str:
        """Get user by ID."""
        user = self.repo.find_by_id(user_id)
        return f'User {user["id"]}: {user["data"]}'


# ============================================================================
# Setup and Usage
# ============================================================================


def main():
    """Main function demonstrating basic DI."""

    print('=' * 70)
    print('Example 1: Basic Dependency Injection')
    print('=' * 70)
    print()

    # Step 1: Create injector
    print('Step 1: Create injector')
    injector = Injector()
    print('[OK] Injector created\n')

    # Step 2: Register services
    print('Step 2: Register services')
    injector.register(Database)
    print('[OK] Database registered')
    injector.register(UserRepository)
    print('[OK] UserRepository registered')
    injector.register(UserService)
    print('[OK] UserService registered\n')

    # Step 3: Resolve services
    print('Step 3: Resolve UserService (dependencies auto-injected)')
    user_service = injector.resolve(UserService)
    print(f'[OK] Resolved: {user_service}\n')

    # Step 4: Use the service
    print('Step 4: Use the service')
    result = user_service.get_user(1)
    print(f'[OK] Result: {result}\n')

    # Additional: Show dependency chain
    print('Dependency Chain:')
    print('  UserService')
    print('  +== UserRepository')
    print('      +== Database')
    print()

    print('=' * 70)
    print('[OK] Example 1 completed successfully!')
    print('=' * 70)


if __name__ == '__main__':
    main()
