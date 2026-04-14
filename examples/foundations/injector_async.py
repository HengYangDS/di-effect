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
import functools
from typing import Awaitable

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_select_sql
from di_effect_adapters.db.sql_builder import build_where_equal
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


class DatabaseConfig:
    """Database configuration."""

    def __init__(self) -> None:
        """Initialize database configuration."""
        self.host = get_env('DI_EFFECT_EXAMPLE_DB_HOST', default=resolve_default_host())
        self.port = get_env_int('DI_EFFECT_EXAMPLE_DB_PORT', default=5432)
        _output().info('config_created')


class AsyncDatabase:
    """Async database connection."""

    def __init__(self, config: Inject[DatabaseConfig]) -> None:
        """Initialize async database connection."""
        self.config = config
        _output().info('database_connected', host=config.host, port=config.port)

    async def query(self, sql: str) -> str:
        """Execute async query."""
        await asyncio.sleep(0.01)  # Simulate async IO
        return f'[Result] {sql}'


class AsyncUserRepository:
    """Async user repository."""

    def __init__(self, db: Inject[AsyncDatabase]) -> None:
        """Initialize async user repository."""
        self.db = db
        _output().info('user_repo_created')

    async def find_user(self, user_id: int) -> dict:
        """Find user asynchronously."""
        sql = append_where_clause(
            build_select_sql('users', ['*']),
            [build_where_equal('id', placeholder=str(user_id))],
        )
        result = await self.db.query(sql)
        return {'id': user_id, 'data': result}


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.injector_async')


async def _async_main() -> Result[str, dict]:
    """Async main function."""
    output = _output()
    output.section('Contracts Layer: Concurrency - Async Injector')
    output.blank()
    output.info('Contract: AsyncInjector for concurrent dependency resolution')
    output.info('Reference: ADR-010 (Concurrency), ADR-012 (DI boundaries)')
    output.blank()

    # Create async injector
    output.section('Step 1: Create AsyncInjector', char='-')
    injector = AsyncInjector()
    output.blank()

    # Register services (classes auto-registered)
    output.section('Step 2: Register services', char='-')
    injector.register(DatabaseConfig)
    injector.register(AsyncDatabase)
    injector.register(AsyncUserRepository)
    output.blank()

    # Resolve asynchronously
    output.section('Step 3: Resolve AsyncUserRepository (async resolution)', char='-')
    repo = await injector.resolve(AsyncUserRepository)
    output.blank()

    # Use the async service
    output.section('Step 4: Use async service', char='-')
    user = await repo.find_user(123)
    output.kv('User', user)
    output.blank()

    output.section('Async injector demonstrated')
    output.blank()
    output.section('Key Contract Points')
    output.info('AsyncInjector for async dependency resolution')
    output.info('Services resolved with await injector.resolve(T)')
    output.info('Dependencies injected via Inject[T] markers')
    output.info('Supports async methods on services')
    output.blank()
    output.info('Next: Read solutions/ for real-world applications')
    output.section('End')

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
# Main
# ============================================================================


def main() -> int:
    """Entry point."""
    _run_async(_async_main())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
