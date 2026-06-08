"""Core lazy dependency marker example.

Responsibility:
    Demonstrate ``Lazy[T]`` for deferring dependency resolution across a local cycle.
Usage:
    Run with ``di-effect repo workflow examples --example examples.core.advanced.lazy_dependencies``.
Boundary:
    Core lazy-resolution behavior only; prefer refactoring real cycles before introducing ``Lazy``.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy
from examples._runtime.output import example_output

# ============================================================================
# Private Helpers
# ============================================================================


class _UserService:
    """User service that needs OrderService."""

    def __init__(self, order_service: Inject['_OrderService']) -> None:
        """Initialize with the order service dependency."""
        # This creates a circular dependency:
        # UserService -> OrderService -> UserService
        self.order_service = order_service
        example_output('di-effect.examples.core.advanced.lazy_dependencies').info(
            '[UserService] Initialized'
        )

    def get_user_orders(self, user_id: int) -> str:
        """Get orders for a user."""
        return f'Orders for user {user_id}: {self.order_service.count_orders(user_id)}'


class _OrderService:
    """Order service that needs UserService."""

    def __init__(self, user_service: Inject[_UserService]) -> None:
        """Initialize with the user service dependency."""
        self.user_service = user_service
        example_output('di-effect.examples.core.advanced.lazy_dependencies').info(
            '[OrderService] Initialized'
        )

    def count_orders(self, _user_id: int) -> int:
        """Count orders for a user."""
        return 42


class _LazyUserService:
    """User service with lazy OrderService reference."""

    def __init__(self, order_service: Inject[Lazy['_LazyOrderService']]) -> None:
        """Initialize with a lazy order service dependency."""
        # Lazy[T] breaks the cycle by deferring resolution
        self._order_service_lazy = order_service
        example_output('di-effect.examples.core.advanced.lazy_dependencies').info(
            '[LazyUserService] Initialized (order_service is lazy)'
        )

    def get_user_orders(self, user_id: int) -> str:
        """Get orders for a user."""
        # Access the lazy dependency when the relevant scope requires it
        order_service = self._order_service_lazy.get()
        return f'Orders for user {user_id}: {order_service.count_orders(user_id)}'


class _LazyOrderService:
    """Order service with lazy UserService reference."""

    def __init__(self, user_service: Inject[Lazy[_LazyUserService]]) -> None:
        """Initialize with a lazy user service dependency."""
        self._user_service_lazy = user_service
        example_output('di-effect.examples.core.advanced.lazy_dependencies').info(
            '[LazyOrderService] Initialized (user_service is lazy)'
        )

    def count_orders(self, _user_id: int) -> int:
        """Count orders for a user."""
        # Could access user_service if the relevant scope requires it: self._user_service_lazy.get()
        return 42


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate lazy dependencies."""
    output = example_output('di-effect.examples.core.advanced.lazy_dependencies')
    output.section('Lazy Dependencies - Breaking Circular Dependencies')
    output.blank()

    # Problem: Circular dependency
    output.section('Problem: Circular Dependency', char='-')
    output.info('UserService depends on OrderService')
    output.info('OrderService depends on UserService')
    output.info('This creates a cycle that cannot be resolved.')
    output.blank()

    output.info('Attempting to register circular dependencies...')
    try:
        bad_injector = Injector()
        bad_injector.register(_UserService)
        bad_injector.register(_OrderService)
        user_svc = bad_injector.resolve(_UserService)
        output.info('ERROR: Should have failed but got: {service}', service=user_svc)
    except Exception as exc:
        output.info('Failed as expected: {error_type}', error_type=type(exc).__name__)
        msg = str(exc)
        if len(msg) > 80:
            output.info('Message: {detail}...', detail=msg[:80])
        else:
            output.info('Message: {detail}', detail=msg)
    output.blank()

    # Resolution: Lazy dependencies
    output.section('Resolution: Lazy[T] Marker', char='-')

    injector = Injector()
    injector.register(_LazyUserService)
    injector.register(_LazyOrderService)

    output.info('Step 1: Register services (with Lazy markers)')
    output.info('[OK] Both services registered')
    output.blank()

    output.info('Step 2: Resolve LazyUserService')
    user_service = injector.resolve(_LazyUserService)
    output.info('[OK] Resolved: {service}', service=user_service)
    output.blank()

    output.info('Step 3: Use the service (lazy dependency resolved on demand)')
    result = user_service.get_user_orders(user_id=123)
    output.info('[OK] Result: {result}', result=result)
    output.blank()

    output.section('Key Concepts')
    output.info('1. Circular dependencies cause resolution deadlock')
    output.info('2. Lazy[T] defers dependency resolution until .get() is called')
    output.info('3. Break the cycle: at least one side must use Lazy[T]')
    output.info('4. Use sparingly: prefer refactoring to eliminate cycles')
    output.section('End')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
