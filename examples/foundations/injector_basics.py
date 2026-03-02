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

import functools
from typing import Any
from typing import Dict

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_db.sql_builder import append_where_clause
from di_effect_db.sql_builder import build_select_sql
from di_effect_db.sql_builder import build_where_equal
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


class Database:
    """Simple database service.

    Simulates a database connection with query execution capability. In production, this would be a
    real database connection pool.
    """

    def query(self, sql: str) -> str:
        """Execute a SQL query and return results.

        Args:
            sql: SQL query string to execute.

        Returns:
            Query result as string (simplified for demo).

        Example:
            >>> db = Database()
            >>> sql = build_select_sql('users', ['*'])
            >>> result = db.query(sql)
            >>> result
            'Result for: <query>'
        """
        _output().info('[Database] Executing: {sql}', sql=sql)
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
            >>> user['id']
            42
        """
        sql = append_where_clause(
            build_select_sql('users', ['*']),
            [build_where_equal('id', placeholder=str(user_id))],
        )
        result = self.db.query(sql)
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
            >>> result
            'User 42: Result for: <query>'
        """
        user = self.repo.find_by_id(user_id)
        return f'User {user["id"]}: {user["data"]}'


# ============================================================================
# Helpers
# ============================================================================


def _related_examples() -> None:
    """Related examples for learning progression.

    Next: injector_dependencies.py - Learn dependency graph construction
    Advanced: injector_scopes.py - Understand lifecycle management (SINGLETON/TRANSIENT)
    See also: examples/notebooks/quickstart/hello_di.ipynb - Interactive learning with exercises
    Pattern: Dependency Injection basics - foundation for all other examples

    Notes:
        Private helper.
    """


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.injector_basics')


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
        [Database] Executing: <query>
        [OK] Result: User 1: Result for: <query>

    Returns:
        int: Exit code for CLI execution.
    """
    output = _output()
    output.section('Example 1: Basic Dependency Injection')
    output.blank()

    # Step 1: Create injector and register services (fluent API)
    output.section('Step 1: Create injector and register services (fluent API)', char='-')
    injector = Injector().register(Database).register(UserRepository).register(UserService)
    output.info('[OK] Created injector with 3 services registered')
    output.blank()

    # Step 2: Resolve services
    output.section('Step 2: Resolve UserService (dependencies auto-injected)', char='-')
    user_service = injector.resolve(UserService)
    output.info('[OK] Resolved: {service}', service=user_service)
    output.blank()

    # Step 3: Use the service
    output.section('Step 3: Use the service', char='-')
    result = user_service.get_user(1)
    output.info('[OK] Result: {result}', result=result)
    output.blank()

    # Additional: Show dependency chain
    output.section('Dependency Chain', char='-')
    output.info('  UserService')
    output.info('  +== UserRepository')
    output.info('      +== Database')
    output.blank()

    output.section('[OK] Example 1 completed successfully!')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
