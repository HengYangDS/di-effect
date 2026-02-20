"""Lazy Dependencies - Breaking Circular Dependencies.

Demonstrates how to use Lazy[T] to break circular dependencies:
- What: Circular dependency problem
- Why: Services that reference each other
- How: Lazy[T] marker defers resolution

Run: python -m examples.foundations.lazy_dependencies
"""

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy

# ============================================================================
# Problem: Circular Dependencies
# ============================================================================


class UserService:
    """User service that needs OrderService."""

    def __init__(self, order_service: Inject['OrderService']) -> None:
        # This creates a circular dependency!
        # UserService → OrderService → UserService
        self.order_service = order_service
        print('[UserService] Initialized')

    def get_user_orders(self, user_id: int) -> str:
        """Get orders for a user."""
        return f'Orders for user {user_id}: {self.order_service.count_orders(user_id)}'


class OrderService:
    """Order service that needs UserService."""

    def __init__(self, user_service: Inject[UserService]) -> None:
        self.user_service = user_service
        print('[OrderService] Initialized')

    def count_orders(self, user_id: int) -> int:  # noqa: ARG002
        """Count orders for a user."""
        return 42


# ============================================================================
# Solution: Lazy Dependencies
# ============================================================================


class LazyUserService:
    """User service with lazy OrderService reference."""

    def __init__(self, order_service: Inject[Lazy['LazyOrderService']]) -> None:
        # Lazy[T] breaks the cycle by deferring resolution
        self._order_service_lazy = order_service
        print('[LazyUserService] Initialized (order_service is lazy)')

    def get_user_orders(self, user_id: int) -> str:
        """Get orders for a user."""
        # Access the lazy dependency when needed
        order_service = self._order_service_lazy.get()
        return f'Orders for user {user_id}: {order_service.count_orders(user_id)}'


class LazyOrderService:
    """Order service with lazy UserService reference."""

    def __init__(self, user_service: Inject[Lazy[LazyUserService]]) -> None:
        self._user_service_lazy = user_service
        print('[LazyOrderService] Initialized (user_service is lazy)')

    def count_orders(self, user_id: int) -> int:  # noqa: ARG002
        """Count orders for a user."""
        # Could access user_service if needed: self._user_service_lazy.get()
        return 42


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate lazy dependencies."""
    print('=' * 70)
    print('Lazy Dependencies - Breaking Circular Dependencies')
    print('=' * 70)
    print()

    # Problem: Circular dependency
    print('Problem: Circular Dependency')
    print('-' * 70)
    print('  UserService depends on OrderService')
    print('  OrderService depends on UserService')
    print('  → This creates a cycle that cannot be resolved!')
    print()

    print('  Attempting to register circular dependencies...')
    try:
        bad_injector = Injector()
        bad_injector.register(UserService)
        bad_injector.register(OrderService)
        # This would create cycle during resolution
        user_svc = bad_injector.resolve(UserService)
        print(f'  ERROR: Should have failed but got: {user_svc}')
    except Exception as e:
        print(f'  ✓ Failed as expected: {type(e).__name__}')
        msg = str(e)
        print(f'    Message: {msg[:80]}...' if len(msg) > 80 else f'    Message: {msg!s}')
    print()

    # Solution: Lazy dependencies
    print('Solution: Lazy[T] Marker')
    print('-' * 70)

    injector = Injector()
    injector.register(LazyUserService)
    injector.register(LazyOrderService)

    print('Step 1: Register services (with Lazy markers)')
    print('  [OK] Both services registered')
    print()

    print('Step 2: Resolve LazyUserService')
    user_service = injector.resolve(LazyUserService)
    print(f'  [OK] Resolved: {user_service}')
    print()

    print('Step 3: Use the service (lazy dependency resolved on demand)')
    result = user_service.get_user_orders(user_id=123)
    print(f'  [OK] Result: {result}')
    print()

    print('=' * 70)
    print('Key Concepts:')
    print('=' * 70)
    print('  1. Circular dependencies cause resolution deadlock')
    print('  2. Lazy[T] defers dependency resolution until .get() is called')
    print('  3. Break the cycle: at least one side must use Lazy[T]')
    print('  4. Use sparingly: prefer refactoring to eliminate cycles')
    print('=' * 70)


if __name__ == '__main__':
    main()
