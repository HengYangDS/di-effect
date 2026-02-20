"""
Example 2: Scoped Services

This example demonstrates service scopes in di-effect:
- SINGLETON: One instance shared across all resolutions
- TRANSIENT: New instance for each resolution
- Default behavior
"""

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Services Definition
# ============================================================================


class Config:
    """Configuration service (typically singleton)."""

    def __init__(self):
        """Initialize configuration."""
        self.app_name = 'MyApp'
        self.version = '0.3.0'
        print(f'[Config] Created instance: {id(self)}')

    def get(self, key: str) -> str:
        """Get configuration value."""
        return getattr(self, key, None)


class Logger:
    """Logger service (typically transient for different contexts)."""

    instance_count = 0

    def __init__(self, config: Inject[Config]):
        """Initialize logger with config."""
        Logger.instance_count += 1
        self.config = config
        self.id = Logger.instance_count
        print(f'[Logger] Created instance #{self.id}: {id(self)}')

    def log(self, message: str):
        """Log a message."""
        app_name = self.config.get('app_name')
        print(f'[{app_name}] Logger #{self.id}: {message}')


class Service:
    """Example service using logger."""

    def __init__(self, logger: Inject[Logger]):
        """Initialize service with logger."""
        self.logger = logger
        print(f'[Service] Created with Logger #{logger.id}')

    def do_work(self):
        """Do some work."""
        self.logger.log('Doing work...')


# ============================================================================
# Examples
# ============================================================================


def example_singleton():
    """Demonstrate SINGLETON scope."""

    print('\n' + '=' * 70)
    print('Example: SINGLETON Scope')
    print('=' * 70)
    print()

    injector = Injector()

    # Register Config as SINGLETON
    print('Registering Config as SINGLETON...')
    injector.register(Config, scope=Scope.SINGLETON)
    print()

    # Resolve multiple times
    print('Resolving Config three times:')
    config1 = injector.resolve(Config)
    config2 = injector.resolve(Config)
    config3 = injector.resolve(Config)
    print()

    # Verify same instance
    print('Verification:')
    print(f'  config1 is config2: {config1 is config2}')
    print(f'  config2 is config3: {config2 is config3}')
    print(f'  All same instance: {id(config1) == id(config2) == id(config3)}')
    print()

    print('[OK] SINGLETON: Only ONE instance created and reused\n')


def example_transient():
    """Demonstrate TRANSIENT scope."""

    print('=' * 70)
    print('Example: TRANSIENT Scope')
    print('=' * 70)
    print()

    injector = Injector()

    # Register Config as SINGLETON (for dependency)
    injector.register(Config, scope=Scope.SINGLETON)

    # Register Logger as TRANSIENT
    print('Registering Logger as TRANSIENT...')
    injector.register(Logger, scope=Scope.TRANSIENT)
    print()

    # Resolve multiple times
    print('Resolving Logger three times:')
    logger1 = injector.resolve(Logger)
    logger2 = injector.resolve(Logger)
    logger3 = injector.resolve(Logger)
    print()

    # Verify different instances
    print('Verification:')
    print(f'  logger1 is logger2: {logger1 is logger2}')
    print(f'  logger2 is logger3: {logger2 is logger3}')
    print(f'  All different instances: {len({id(logger1), id(logger2), id(logger3)}) == 3}')
    print()

    print('[OK] TRANSIENT: NEW instance created for each resolution\n')


def example_mixed_scopes():
    """Demonstrate mixed scopes in dependency tree."""

    print('=' * 70)
    print('Example: Mixed Scopes in Dependency Tree')
    print('=' * 70)
    print()

    injector = Injector()

    # Setup: Config=SINGLETON, Logger=TRANSIENT, Service=default(TRANSIENT)
    print('Setup:')
    print('  Config: SINGLETON')
    print('  Logger: TRANSIENT')
    print('  Service: default (TRANSIENT)')
    print()

    injector.register(Config, scope=Scope.SINGLETON)
    injector.register(Logger, scope=Scope.TRANSIENT)
    injector.register(Service)  # Default scope
    print()

    # Resolve Service multiple times
    print('Resolving Service three times:')
    service1 = injector.resolve(Service)
    service2 = injector.resolve(Service)
    service3 = injector.resolve(Service)
    print()

    # Each Service gets its own Logger, but shares Config
    print('Result:')
    print('  3 different Service instances created')
    print('  3 different Logger instances created (one per Service)')
    print('  1 Config instance shared by all Loggers')
    print()

    print('[OK] Mixed scopes work correctly in dependency tree\n')


def example_default_scope():
    """Demonstrate default scope behavior."""

    print('=' * 70)
    print('Example: Default Scope (TRANSIENT)')
    print('=' * 70)
    print()

    injector = Injector()

    # Register without specifying scope (defaults to TRANSIENT)
    print('Registering Config without scope (defaults to TRANSIENT)...')
    injector.register(Config)
    print()

    # Resolve multiple times
    print('Resolving Config three times:')
    config1 = injector.resolve(Config)
    config2 = injector.resolve(Config)
    config3 = injector.resolve(Config)
    print()

    # Verify different instances
    print('Verification:')
    print(f'  config1 is config2: {config1 is config2}')
    print(f'  All different instances: {len({id(config1), id(config2), id(config3)}) == 3}')
    print()

    print('[OK] Default scope is TRANSIENT (new instance each time)\n')


# ============================================================================
# Main
# ============================================================================


def main():
    """Run all scope examples."""

    print('\n' + '=' * 70)
    print('Example 2: Scoped Services')
    print('=' * 70)

    # Run examples
    example_singleton()
    example_transient()
    example_mixed_scopes()
    example_default_scope()

    print('=' * 70)
    print('Key Takeaways:')
    print('=' * 70)
    print('1. SINGLETON: One shared instance (use for configs, connections)')
    print('2. TRANSIENT: New instance each time (default, use for services)')
    print('3. Mixed scopes work correctly in dependency trees')
    print('4. Choose scope based on service lifecycle needs')
    print('=' * 70)


if __name__ == '__main__':
    main()
