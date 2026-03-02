"""Contracts Layer: Injector Contract - Scopes.

Demonstrates SINGLETON and TRANSIENT scopes.

Architecture Layer: Contracts (Core Runtime)
Contract: Service lifecycle with scopes
Reference: ADR-010, ADR-016

Run: python -m examples.foundations.injector_scopes
"""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


class Config:
    """Configuration (should be SINGLETON)."""

    _count = 0

    def __init__(self) -> None:
        """Initialize configuration instance."""
        Config._count += 1
        self.id = Config._count
        default_host = resolve_default_host()
        self.db_url = get_env(
            'DI_EFFECT_EXAMPLE_DB_URL',
            default=f'postgresql://{default_host}/db',
        )
        _output().info('[Config #{config_id}] Created', config_id=self.id)


class ConnectionPool:
    """Connection pool (should be SINGLETON)."""

    _count = 0

    def __init__(self, config: Inject[Config]) -> None:
        """Initialize connection pool."""
        ConnectionPool._count += 1
        self.id = ConnectionPool._count
        self.config = config
        _output().info(
            '[Pool #{pool_id}] Created with Config #{config_id}',
            pool_id=self.id,
            config_id=config.id,
        )


class RequestHandler:
    """Request handler (should be TRANSIENT)."""

    _count = 0

    def __init__(self, pool: Inject[ConnectionPool]) -> None:
        """Initialize request handler."""
        RequestHandler._count += 1
        self.id = RequestHandler._count
        self.pool = pool
        _output().info(
            '[Handler #{handler_id}] Created with Pool #{pool_id}',
            handler_id=self.id,
            pool_id=pool.id,
        )


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.injector_scopes')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate scope contract."""
    output = _output()
    output.section('Contracts Layer: Injector Contract - Scopes')
    output.blank()
    output.info('Contract: SINGLETON (shared) vs TRANSIENT (per-resolution)')
    output.info('Reference: ADR-010 (Concurrency), ADR-016 (Cache)')
    output.blank()

    injector = Injector()

    # Register with explicit scopes
    output.section('Step 1: Register services with scopes', char='-')
    injector.register(Config, scope=Scope.SINGLETON)
    injector.register(ConnectionPool, scope=Scope.SINGLETON)
    injector.register(RequestHandler, scope=Scope.TRANSIENT)  # Default
    output.blank()

    # Demonstrate SINGLETON
    output.section('Step 2: Resolve Config (SINGLETON) twice', char='-')
    config1 = injector.resolve(Config)
    config2 = injector.resolve(Config)
    output.kv('Same instance?', config1 is config2)
    output.blank()

    # Demonstrate SINGLETON with dependencies
    output.section('Step 3: Resolve ConnectionPool (SINGLETON) twice', char='-')
    pool1 = injector.resolve(ConnectionPool)
    pool2 = injector.resolve(ConnectionPool)
    output.kv('Same instance?', pool1 is pool2)
    output.blank()

    # Demonstrate TRANSIENT
    output.section('Step 4: Resolve RequestHandler (TRANSIENT) twice', char='-')
    handler1 = injector.resolve(RequestHandler)
    handler2 = injector.resolve(RequestHandler)
    output.kv('Same instance?', handler1 is handler2)
    output.kv('Both use same pool?', handler1.pool is handler2.pool)
    output.blank()

    # Demonstrate mixed scopes
    output.section('Step 5: Resolve 3 more handlers (all share pool)', char='-')
    for _ in range(3):
        handler = injector.resolve(RequestHandler)
        output.info(
            '  Handler #{handler_id} -> Pool #{pool_id}',
            handler_id=handler.id,
            pool_id=handler.pool.id,
        )
    output.blank()

    output.section('[OK] Scope contract demonstrated')
    output.blank()
    output.section('Key Contract Points')
    output.info('SINGLETON: One shared instance (config, pools, caches)')
    output.info('TRANSIENT: New instance per resolve (handlers, requests)')
    output.info('Mixed scopes work correctly in dependency trees')
    output.info('Scope controls service lifetime')
    output.blank()
    output.info('Next: Read tools/ for composition utilities')
    output.section('End')


if __name__ == '__main__':
    main()
