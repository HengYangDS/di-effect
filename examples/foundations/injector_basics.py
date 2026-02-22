"""Contracts Layer: Injector Contract - Basics.

Architecture Layer: Contracts (Core DI)
Contract: Injector - dependency injection container
Reference: ADR-012 (DI boundaries), ADR-007 (Scope management)

This example demonstrates the core concepts of dependency injection in di-effect:
- Service definition with clear responsibilities
- Dependency markers (Inject[T]) for explicit DI
- Service registration (automatic constructor inspection)
- Service resolution with automatic dependency graph construction

Run: python -m examples.foundations.injector_basics
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

# ============================================================================
# Services Definition
# ============================================================================


class Database:
    """Simple database service.

    Simulates a database connection with query execution capability.
    In production, this would be a real database connection pool.
    """

    def query(self, sql: str) -> str:
        """Execute a SQL query and return results.

        Args:
            sql: SQL query string to execute.

        Returns:
            Query result as string (simplified for demo).

        Example:
            >>> db = Database()
            >>> result = db.query('SELECT * FROM users')
            >>> print(result)
            Result for: SELECT * FROM users
        """
        print(f'[Database] Executing: {sql}')
        return f'Result for: {sql}'


class UserRepository:
    """Repository for user data access.

    Follows Repository pattern: encapsulates data access logic,
    depends on Database service (injected via constructor).
    """

    def __init__(self, db: Inject[Database]) -> None:
        """Initialize repository with injected database.

        Args:
            db: Database service (injected by Injector via Inject[T] marker).

        Note:
            The Inject[T] marker tells the Injector that this parameter
            should be resolved from the DI container, not passed manually.
        """
        self.db = db

    def find_by_id(self, user_id: int) -> Dict[str, Any]:
        """Find user by ID.

        Args:
            user_id: Unique user identifier.

        Returns:
            User data dictionary with 'id' and 'data' keys.

        Example:
            >>> repo = UserRepository(db)
            >>> user = repo.find_by_id(42)
            >>> print(user['id'])
            42
        """
        result = self.db.query(f'SELECT * FROM users WHERE id={user_id}')
        return {'id': user_id, 'data': result}


class UserService:
    """Business logic for users.

    Service layer: orchestrates business operations, depends on Repository.
    This demonstrates multi-level dependency injection:
    UserService -> UserRepository -> Database
    """

    def __init__(self, repo: Inject[UserRepository]) -> None:
        """Initialize service with injected repository.

        Args:
            repo: UserRepository (injected by Injector via Inject[T] marker).

        Note:
            The injector automatically resolves the full dependency chain:
            UserService needs UserRepository, which needs Database.
            All three are constructed and wired automatically.
        """
        self.repo = repo

    def get_user(self, user_id: int) -> str:
        """Get user by ID.

        Args:
            user_id: Unique user identifier.

        Returns:
            Formatted user information string.

        Example:
            >>> service = UserService(repo)
            >>> result = service.get_user(42)
            >>> print(result)
            User 42: Result for: SELECT * FROM users WHERE id=42
        """
        user = self.repo.find_by_id(user_id)
        return f'User {user["id"]}: {user["data"]}'


# ============================================================================
# Related Examples
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Next: injector_dependencies.py - Learn dependency graph construction
    Advanced: injector_scopes.py - Understand lifecycle management (SINGLETON/TRANSIENT)
    See also: examples/notebooks/quickstart/hello_di.ipynb - Interactive learning with exercises
    Pattern: Dependency Injection basics - foundation for all other examples
    """


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate basic dependency injection with automatic dependency resolution.

    This function shows the complete DI workflow:
    1. Create Injector (DI container)
    2. Register services (no manual wiring needed)
    3. Resolve services (automatic dependency graph construction)
    4. Use services (just like regular objects)

    Key Learning Points:
        - Injector.register() inspects constructor signatures automatically
        - Inject[T] markers indicate dependencies to be injected
        - Dependency graph is resolved automatically (topological sort)
        - Services are constructed lazily on first resolve
        - No manual wiring or factory code needed

    Example Output:
        Step 1: Create injector and register services (fluent API)
        [OK] Created injector with 3 services registered

        Step 2: Resolve UserService (dependencies auto-injected)
        [OK] Resolved: <UserService object>

        Step 3: Use the service
        [Database] Executing: SELECT * FROM users WHERE id=1
        [OK] Result: User 1: Result for: SELECT * FROM users WHERE id=1
    """
    print('=' * 70)
    print('Example 1: Basic Dependency Injection')
    print('=' * 70)
    print()

    # Step 1: Create injector and register services (fluent API)
    print('Step 1: Create injector and register services (fluent API)')
    injector = Injector().register(Database).register(UserRepository).register(UserService)
    print('[OK] Created injector with 3 services registered\n')

    # Step 2: Resolve services
    print('Step 2: Resolve UserService (dependencies auto-injected)')
    user_service = injector.resolve(UserService)
    print(f'[OK] Resolved: {user_service}\n')

    # Step 3: Use the service
    print('Step 3: Use the service')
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
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
