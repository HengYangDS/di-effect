"""Contracts Layer: Injector Contract - Scopes.

Demonstrates SINGLETON and TRANSIENT scopes.

Architecture Layer: Contracts (Core Runtime)
Contract: Service lifecycle with scopes
Reference: ADR-010, ADR-016

Run: python -m examples.contracts.injector.02_scopes
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Services
# ============================================================================


class Config:
    """Configuration (should be SINGLETON)."""

    _count = 0

    def __init__(self) -> None:
        Config._count += 1
        self.id = Config._count
        self.db_url = 'postgresql://localhost/db'
        print(f'[Config #{self.id}] Created')


class ConnectionPool:
    """Connection pool (should be SINGLETON)."""

    _count = 0

    def __init__(self, config: Inject[Config]) -> None:
        ConnectionPool._count += 1
        self.id = ConnectionPool._count
        self.config = config
        print(f'[Pool #{self.id}] Created with Config #{config.id}')


class RequestHandler:
    """Request handler (should be TRANSIENT)."""

    _count = 0

    def __init__(self, pool: Inject[ConnectionPool]) -> None:
        RequestHandler._count += 1
        self.id = RequestHandler._count
        self.pool = pool
        print(f'[Handler #{self.id}] Created with Pool #{pool.id}')


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate scope contract."""
    print('=' * 70)
    print('Contracts Layer: Injector Contract - Scopes')
    print('=' * 70)
    print()
    print('Contract: SINGLETON (shared) vs TRANSIENT (per-resolution)')
    print('Reference: ADR-010 (Concurrency), ADR-016 (Cache)')
    print()

    injector = Injector()

    # Register with explicit scopes
    print('Step 1: Register services with scopes')
    injector.register(Config, scope=Scope.SINGLETON)
    injector.register(ConnectionPool, scope=Scope.SINGLETON)
    injector.register(RequestHandler, scope=Scope.TRANSIENT)  # Default
    print()

    # Demonstrate SINGLETON
    print('Step 2: Resolve Config (SINGLETON) twice')
    config1 = injector.resolve(Config)
    config2 = injector.resolve(Config)
    print(f'  Same instance? {config1 is config2}')
    print()

    # Demonstrate SINGLETON with dependencies
    print('Step 3: Resolve ConnectionPool (SINGLETON) twice')
    pool1 = injector.resolve(ConnectionPool)
    pool2 = injector.resolve(ConnectionPool)
    print(f'  Same instance? {pool1 is pool2}')
    print()

    # Demonstrate TRANSIENT
    print('Step 4: Resolve RequestHandler (TRANSIENT) twice')
    handler1 = injector.resolve(RequestHandler)
    handler2 = injector.resolve(RequestHandler)
    print(f'  Same instance? {handler1 is handler2}')
    print(f'  Both use same pool? {handler1.pool is handler2.pool}')
    print()

    # Demonstrate mixed scopes
    print('Step 5: Resolve 3 more handlers (all share pool)')
    for _ in range(3):
        handler = injector.resolve(RequestHandler)
        print(f'  Handler #{handler.id} -> Pool #{handler.pool.id}')
    print()

    print('=' * 70)
    print('[OK] Scope contract demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - SINGLETON: One shared instance (config, pools, caches)')
    print('  - TRANSIENT: New instance per resolve (handlers, requests)')
    print('  - Mixed scopes work correctly in dependency trees')
    print('  - Scope controls service lifetime')
    print()
    print('Next: Read tools/ for composition utilities')
    print('=' * 70)


if __name__ == '__main__':
    main()
