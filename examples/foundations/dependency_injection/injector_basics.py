"""Contracts Layer: Injector Contract - Basics.

Architecture Layer: Contracts (Core DI)
Contract: Injector - dependency injection container
Reference: ADR-012 (DI boundaries), ADR-007 (Scope management)

This example demonstrates the core concepts of dependency injection in di-effect:
- Service definition with clear responsibilities
- Dependency markers (Inject[T]) for explicit DI
- Service registration (automatic constructor inspection)
- Service resolution with automatic dependency graph construction

Run: di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_basics
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from examples._runtime.output import example_output

# ============================================================================
# Private Helpers
# ============================================================================


class _Database:
    """Simple database service."""

    def query(self, sql: str) -> str:
        """Return a visible query result for the demo."""
        example_output('di-effect.examples.foundations.dependency_injection.injector_basics').info(
            '[Database] Executing: {sql}', sql=sql
        )
        return f'Result for: {sql}'


class _UserRepository:
    """Repository for user data access."""

    def __init__(self, db: Inject[_Database]) -> None:
        """Store the injector-provided database service."""
        self.db = db

    def find_by_id(self, user_id: int) -> Dict[str, Any]:
        """Return user data loaded through the injected database."""
        sql = append_where_clause(
            build_select_sql('users', ['*']),
            [build_where_equal('id', placeholder=str(user_id))],
        )
        result = self.db.query(sql)
        return {'id': user_id, 'data': result}


class _UserService:
    """Business logic for users."""

    def __init__(self, repo: Inject[_UserRepository]) -> None:
        """Store the injector-provided repository."""
        self.repo = repo

    def get_user(self, user_id: int) -> str:
        """Return formatted user data."""
        user = self.repo.find_by_id(user_id)
        return f'User {user["id"]}: {user["data"]}'


def _related_examples() -> None:
    """Reserve related-example metadata for documentation discovery."""


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate constructor injection across a three-service dependency chain."""
    output = example_output('di-effect.examples.foundations.dependency_injection.injector_basics')
    output.section('Example 1: Basic Dependency Injection')
    output.blank()

    # Step 1: Create injector and register services (fluent API)
    output.section('Step 1: Create injector and register services (fluent API)', char='-')
    injector = Injector().register(_Database).register(_UserRepository).register(_UserService)
    output.info('[OK] Created injector with 3 services registered')
    output.blank()

    # Step 2: Resolve services
    output.section('Step 2: Resolve UserService (dependencies auto-injected)', char='-')
    user_service = injector.resolve(_UserService)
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


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
