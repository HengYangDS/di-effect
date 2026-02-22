"""Contracts Layer: Concurrency - Async Injector.

Demonstrates AsyncInjector for concurrent dependency resolution.

Architecture Layer: Contracts (Core Runtime)
Contract: Async dependency resolution
Reference: ADR-010, ADR-012

Run: python -m examples.foundations.injector_async
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import Awaitable

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success

# ============================================================================
# Helpers
# ============================================================================


async def _async_main() -> Result[str, dict]:
    """Async main function."""
    print('=' * 70)
    print('Contracts Layer: Concurrency - Async Injector')
    print('=' * 70)
    print()
    print('Contract: AsyncInjector for concurrent dependency resolution')
    print('Reference: ADR-010 (Concurrency), ADR-012 (DI boundaries)')
    print()

    # Create async injector
    print('Step 1: Create AsyncInjector')
    injector = AsyncInjector()
    print()

    # Register services (classes auto-registered)
    print('Step 2: Register services')
    injector.register(DatabaseConfig)
    injector.register(AsyncDatabase)
    injector.register(AsyncUserRepository)
    print()

    # Resolve asynchronously
    print('Step 3: Resolve AsyncUserRepository (async resolution)')
    repo = await injector.resolve(AsyncUserRepository)
    print()

    # Use the async service
    print('Step 4: Use async service')
    user = await repo.find_user(123)
    print(f'  User: {user}')
    print()

    print('=' * 70)
    print('[OK] Async injector demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - AsyncInjector for async dependency resolution')
    print('  - Services resolved with await injector.resolve(T)')
    print('  - Dependencies injected via Inject[T] markers')
    print('  - Supports async methods on services')
    print()
    print('Next: Read solutions/ for real-world applications')
    print('=' * 70)

    return Success(value=user)


def _run_async(coro: Awaitable[Result]) -> Result:
    """Run async coroutine."""
    runner = getattr(asyncio, 'run', None)
    if runner is not None:
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


# ============================================================================
# Services
# ============================================================================


class DatabaseConfig:
    """Database configuration."""

    def __init__(self) -> None:
        self.host = 'localhost'
        self.port = 5432
        print('[Config] Created')


class AsyncDatabase:
    """Async database connection."""

    def __init__(self, config: Inject[DatabaseConfig]) -> None:
        self.config = config
        print(f'[Database] Connected to {config.host}:{config.port}')

    async def query(self, sql: str) -> str:
        """Execute async query."""
        await asyncio.sleep(0.01)  # Simulate async IO
        return f'[Result] {sql}'


class AsyncUserRepository:
    """Async user repository."""

    def __init__(self, db: Inject[AsyncDatabase]) -> None:
        self.db = db
        print('[UserRepo] Created')

    async def find_user(self, user_id: int) -> dict:
        """Find user asynchronously."""
        result = await self.db.query(f'SELECT * FROM users WHERE id={user_id}')
        return {'id': user_id, 'data': result}


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Entry point."""
    _run_async(_async_main())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
