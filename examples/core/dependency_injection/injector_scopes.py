"""Core dependency injection scope example.

Responsibility:
    Demonstrate ``SINGLETON`` and ``TRANSIENT`` service lifetimes.
Usage:
    Run with ``di-effect repo workflow examples --example
    examples.core.dependency_injection.injector_scopes``.
Boundary:
    Core service lifecycle behavior only; request frameworks and pools stay local doubles.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from examples._runtime.output import example_output

# ============================================================================
# Private Helpers
# ============================================================================


class _Config:
    """Configuration (should be SINGLETON)."""

    _count = 0

    def __init__(self) -> None:
        """Initialize configuration instance."""
        _Config._count += 1
        self.id = _Config._count
        default_host = resolve_default_host()
        self.db_url = get_env(
            'DI_EFFECT_EXAMPLE_DB_URL',
            default=f'postgresql://{default_host}/db',
        )
        example_output('di-effect.examples.core.dependency_injection.injector_scopes').info(
            '[Config #{config_id}] Created', config_id=self.id
        )


class _ConnectionPool:
    """Connection pool (should be SINGLETON)."""

    _count = 0

    def __init__(self, config: Inject[_Config]) -> None:
        """Initialize connection pool."""
        _ConnectionPool._count += 1
        self.id = _ConnectionPool._count
        self.config = config
        example_output('di-effect.examples.core.dependency_injection.injector_scopes').info(
            '[Pool #{pool_id}] Created with Config #{config_id}',
            pool_id=self.id,
            config_id=config.id,
        )


class _RequestHandler:
    """Request handler (should be TRANSIENT)."""

    _count = 0

    def __init__(self, pool: Inject[_ConnectionPool]) -> None:
        """Initialize request handler."""
        _RequestHandler._count += 1
        self.id = _RequestHandler._count
        self.pool = pool
        example_output('di-effect.examples.core.dependency_injection.injector_scopes').info(
            '[Handler #{handler_id}] Created with Pool #{pool_id}',
            handler_id=self.id,
            pool_id=pool.id,
        )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate scope contract."""
    output = example_output('di-effect.examples.core.dependency_injection.injector_scopes')
    output.section('Core Injector: Scopes')
    output.blank()
    output.info('Contract: SINGLETON (shared) vs TRANSIENT (per-resolution)')
    output.info('Reference: ADR-010 (Concurrency), ADR-016 (Cache)')
    output.blank()

    injector = Injector()

    # Register with explicit scopes
    output.section('Step 1: Register services with scopes', char='-')
    injector.register(_Config, scope=Scope.SINGLETON)
    injector.register(_ConnectionPool, scope=Scope.SINGLETON)
    injector.register(_RequestHandler, scope=Scope.TRANSIENT)  # Default
    output.blank()

    # Demonstrate SINGLETON
    output.section('Step 2: Resolve Config (SINGLETON) twice', char='-')
    config1 = injector.resolve(_Config)
    config2 = injector.resolve(_Config)
    output.kv('Same instance?', config1 is config2)
    output.blank()

    # Demonstrate SINGLETON with dependencies
    output.section('Step 3: Resolve ConnectionPool (SINGLETON) twice', char='-')
    pool1 = injector.resolve(_ConnectionPool)
    pool2 = injector.resolve(_ConnectionPool)
    output.kv('Same instance?', pool1 is pool2)
    output.blank()

    # Demonstrate TRANSIENT
    output.section('Step 4: Resolve RequestHandler (TRANSIENT) twice', char='-')
    handler1 = injector.resolve(_RequestHandler)
    handler2 = injector.resolve(_RequestHandler)
    output.kv('Same instance?', handler1 is handler2)
    output.kv('Both use same pool?', handler1.pool is handler2.pool)
    output.blank()

    # Demonstrate mixed scopes
    output.section('Step 5: Resolve 3 more handlers (all share pool)', char='-')
    for _ in range(3):
        handler = injector.resolve(_RequestHandler)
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
    output.info('Next: inspect examples/reference.md for current proof commands')
    output.section('End')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
