"""Example 04: TRANSIENT Scope (Default).

Demonstrates TRANSIENT scope for new instances per resolution.

Run: python -m examples.01-basics.04_scopes_transient
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Services Definition
# ============================================================================


class RequestContext:
    """Per-request context (should be transient)."""

    _instance_count = 0

    def __init__(self) -> None:
        RequestContext._instance_count += 1
        self.request_id = RequestContext._instance_count
        self.user_id = None
        print(f'[RequestContext #{self.request_id}] Created')


class RequestLogger:
    """Per-request logger (should be transient)."""

    _instance_count = 0

    def __init__(self, context: Inject[RequestContext]) -> None:
        RequestLogger._instance_count += 1
        self.instance_id = RequestLogger._instance_count
        self.context = context
        print(f'[Logger #{self.instance_id}] Created for request #{context.request_id}')

    def log(self, message: str) -> None:
        """Log a message with request context."""
        print(f'[Request #{self.context.request_id}] {message}')


class UserService:
    """User service with request-scoped dependencies."""

    def __init__(self, context: Inject[RequestContext], logger: Inject[RequestLogger]) -> None:
        self.context = context
        self.logger = logger
        self.logger.log('UserService initialized')

    def process_request(self, user_id: int) -> dict:
        """Process a user request."""
        self.context.user_id = user_id
        self.logger.log(f'Processing request for user {user_id}')
        return {'request_id': self.context.request_id, 'user_id': user_id, 'status': 'success'}


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run the TRANSIENT scope example."""
    print('=' * 70)
    print('Example 04: TRANSIENT Scope (Default)')
    print('=' * 70)
    print()

    injector = Injector()

    # Register services with TRANSIENT scope (explicit, though it's the default)
    print('Registering services with TRANSIENT scope...')
    injector.register(RequestContext, scope=Scope.TRANSIENT)
    injector.register(RequestLogger, scope=Scope.TRANSIENT)
    injector.register(UserService, scope=Scope.TRANSIENT)
    print()

    # Resolve multiple times - each gets new instances
    print('Resolving RequestContext twice:')
    context1 = injector.resolve(RequestContext)
    context2 = injector.resolve(RequestContext)
    print(f'  Same instance? {context1 is context2}')
    print(f'  context1.id={context1.request_id}, context2.id={context2.request_id}')
    print()

    # Simulate handling multiple requests
    print('Simulating 3 separate requests:')
    print()

    for i in range(1, 4):
        print(f'--- Request {i} ---')
        service = injector.resolve(UserService)
        result = service.process_request(user_id=100 + i)
        print(f'  Result: {result}')
        print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - TRANSIENT scope creates NEW instance per resolution')
    print('  - Perfect for: request handlers, per-operation state')
    print('  - Each resolution gets independent instances')
    print('  - Default scope if not specified')
    print('  - Use for stateful services that should not be shared')
    print('=' * 70)


if __name__ == '__main__':
    main()
