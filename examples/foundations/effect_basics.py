"""Contracts Layer: Effect Contract - Basics.

Architecture Layer: Contracts (Core Runtime)
Contract: Effect[R, E, T] - context-dependent computation
Reference: ADR-023 (Effect boundaries), Reader + Result monad

Run: python -m examples.foundations.effect_basics
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.result.result import Result
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Domain Types
# ============================================================================


class Config:
    """Application configuration."""

    def __init__(self, api_key: str, timeout: int) -> None:
        self.api_key = api_key
        self.timeout = timeout


# ============================================================================
# Effect Examples
# ============================================================================


def get_api_key() -> Effect[Config, str, str]:
    """Read API key from config context."""
    return Effect(lambda ctx: Success(value=ctx.api_key))


def get_timeout() -> Effect[Config, str, int]:
    """Read timeout from config context."""
    return Effect(lambda ctx: Success(value=ctx.timeout))


def validate_api_key(key: str) -> Effect[Config, str, str]:
    """Validate API key."""
    if len(key) < 10:
        return Effect(lambda _ctx: Failure(error='API key too short'))
    return Effect(lambda _ctx: Success(value=key))


def build_url(key: str) -> Effect[Config, str, str]:
    """Build URL using API key."""
    return Effect(lambda _ctx: Success(value=f'https://api.example.com?key={key}'))


# ============================================================================
# Main
# ============================================================================


def main() -> None:  # noqa: PLR0915 - Multiple examples needed for pedagogy
    """Demonstrate Effect[R, E, T] contract."""
    print('=' * 70)
    print('Contracts Layer: Effect Contract - Basics')
    print('=' * 70)
    print()
    print('Contract: Effect[R, E, T] defers computation until context provided')
    print('Reference: ADR-023 (Effect boundaries), Reader + Result monad')
    print()

    # Example 1: Pure value
    print('Example 1: Pure value (lift into Effect)')
    effect1 = Effect.pure(42)
    config = Config(api_key='secret123456', timeout=30)
    result1 = effect1.run(config)
    print(
        f'  Effect.pure(42).run(config): {result1.value if result1.is_success() else result1.error}'
    )
    print()

    # Example 2: Read from context
    print('Example 2: Read from context')
    effect2 = get_api_key()
    result2 = effect2.run(config)
    print(
        f'  get_api_key().run(config): {result2.value if result2.is_success() else result2.error}'
    )
    print()

    # Example 3: Chain with flat_map
    print('Example 3: Chain Effects with flat_map')
    effect3 = get_api_key().flat_map(validate_api_key).flat_map(build_url)
    result3 = effect3.run(config)
    print(f'  Chained result: {result3.value if result3.is_success() else result3.error}')
    print()

    # Example 4: Validation failure
    print('Example 4: Validation failure')
    bad_config = Config(api_key='short', timeout=30)
    result4 = effect3.run(bad_config)
    print(f'  With bad config: {result4.error if result4.is_failure() else result4.value}')
    print()

    # Example 5: Combine Effects with zip
    print('Example 5: Combine Effects with zip')
    effect5 = get_api_key().zip(get_timeout())
    result5 = effect5.run(config)
    if result5.is_success():
        key, timeout = result5.value
        print(f'  Zipped: api_key={key}, timeout={timeout}')
    print()

    # Example 6: Fallback with alt
    print('Example 6: Fallback with alt')
    failing_effect = Effect(lambda _ctx: Failure(error='Primary failed'))
    fallback_effect = Effect(lambda _ctx: Success(value='fallback value'))
    effect6 = failing_effect.alt(fallback_effect)
    result6 = effect6.run(config)
    print(f'  With fallback: {result6.value if result6.is_success() else result6.error}')
    print()

    # Example 7: Error recovery with map_error
    print('Example 7: Error recovery and transformation')

    def risky_operation(ctx: Config) -> Result[str, int]:
        # Simulate an operation that might fail
        if ctx.timeout < 2:
            return Failure(error='Timeout too short')
        return Success(value=42)

    def recover_from_error(error: str) -> str:
        return f'Recovered: {error} (using default)'

    risky_effect = Effect(risky_operation)

    # Run with short timeout (will fail)
    short_timeout_config = Config(api_key='key123', timeout=1)
    result7a = risky_effect.run(short_timeout_config)
    print(f'  Short timeout (fails): {result7a.value if result7a.is_success() else result7a.error}')

    # Run with adequate timeout (succeeds)
    result7b = risky_effect.run(config)
    print(f'  Adequate timeout: {result7b.value if result7b.is_success() else result7b.error}')
    print()

    print('=' * 70)
    print('[OK] Effect contract demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - Effect[R, E, T] defers computation until context R provided')
    print('  - Combines Reader (context) + Result (errors)')
    print('  - .map() transforms success values')
    print('  - .flat_map() chains context-dependent computations')
    print('  - .alt() provides fallback on failure')
    print('  - .zip() combines multiple Effects')
    print('  - Context determines behavior (different configs = different results)')
    print()
    print('Next: effect_patterns.py for practical workflows')
    print('=' * 70)


if __name__ == '__main__':
    main()
