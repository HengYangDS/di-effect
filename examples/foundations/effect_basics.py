"""Contracts Layer: Effect Contract - Basics.

Architecture Layer: Contracts (Core Runtime)
Contract: Effect[R, E, T] - context-dependent computation
Reference: ADR-023 (Effect boundaries), Reader + Result monad

Run: python -m examples.foundations.effect_basics
"""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.effect import Effect
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    return ConsoleOutput('di-effect.examples.effect_basics')


# ============================================================================
# Main
# ============================================================================


def main() -> None:  # noqa: PLR0915 - narrative example
    """Demonstrate Effect[R, E, T] contract."""
    output = _output()
    output.section('Contracts Layer: Effect Contract - Basics')
    output.blank()
    output.info('Contract: Effect[R, E, T] defers computation until context provided')
    output.info('Reference: ADR-023 (Effect boundaries), Reader + Result monad')
    output.blank()

    # Example 1: Pure value
    output.section('Example 1: Pure value (lift into Effect)', char='-')
    effect1 = Effect.pure(42)
    config = Config(api_key='secret123456', timeout=30)
    result1 = effect1.run(config)
    output.kv(
        'Effect.pure(42).run(config)',
        result1.value if result1.is_success() else result1.error,
    )
    output.blank()

    # Example 2: Read from context
    output.section('Example 2: Read from context', char='-')
    effect2 = get_api_key()
    result2 = effect2.run(config)
    output.kv(
        'get_api_key().run(config)',
        result2.value if result2.is_success() else result2.error,
    )
    output.blank()

    # Example 3: Chain with flat_map
    output.section('Example 3: Chain Effects with flat_map', char='-')
    effect3 = get_api_key().flat_map(validate_api_key).flat_map(build_url)
    result3 = effect3.run(config)
    output.kv('Chained result', result3.value if result3.is_success() else result3.error)
    output.blank()

    # Example 4: Validation failure
    output.section('Example 4: Validation failure', char='-')
    bad_config = Config(api_key='short', timeout=30)
    result4 = effect3.run(bad_config)
    output.kv('With bad config', result4.error if result4.is_failure() else result4.value)
    output.blank()

    # Example 5: Combine Effects with zip
    output.section('Example 5: Combine Effects with zip', char='-')
    effect5 = get_api_key().zip(get_timeout())
    result5 = effect5.run(config)
    if result5.is_success():
        key, timeout = result5.value
        output.kv('Zipped api_key', key)
        output.kv('Zipped timeout', timeout)
    output.blank()

    # Example 6: Fallback with alt
    output.section('Example 6: Fallback with alt', char='-')
    failing_effect = Effect(lambda _ctx: Failure(error='Primary failed'))
    fallback_effect = Effect(lambda _ctx: Success(value='fallback value'))
    effect6 = failing_effect.alt(fallback_effect)
    result6 = effect6.run(config)
    output.kv('With fallback', result6.value if result6.is_success() else result6.error)
    output.blank()

    # Example 7: Error recovery with map_error
    output.section('Example 7: Error recovery and transformation', char='-')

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
    output.kv('Short timeout (fails)', result7a.value if result7a.is_success() else result7a.error)

    # Run with adequate timeout (succeeds)
    result7b = risky_effect.run(config)
    output.kv('Adequate timeout', result7b.value if result7b.is_success() else result7b.error)
    output.blank()

    output.section('Effect contract demonstrated')
    output.blank()
    output.section('Key Contract Points')
    output.info('Effect[R, E, T] defers computation until context R provided')
    output.info('Combines Reader (context) + Result (errors)')
    output.info('.map() transforms success values')
    output.info('.flat_map() chains context-dependent computations')
    output.info('.alt() provides fallback on failure')
    output.info('.zip() combines multiple Effects')
    output.info('Context determines behavior (different configs = different results)')
    output.blank()
    output.info('Next: effect_patterns.py for practical workflows')
    output.section('End')


if __name__ == '__main__':
    main()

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
