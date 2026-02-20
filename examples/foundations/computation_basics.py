"""Contracts Layer: Computation Contract - Basics.

Architecture Layer: Contracts (Core Runtime)
Contract: Computation[R, E, T] - function with dependency metadata
Reference: ADR-012 (DI boundaries), Computation wraps Effect

Run: python -m examples.foundations.computation_basics
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success

# ============================================================================
# Services
# ============================================================================


class Logger:
    """Logging service."""

    def log(self, msg: str) -> None:
        print(f'[LOG] {msg}')


class Database:
    """Database service."""

    def __init__(self, logger: Inject[Logger]) -> None:
        self.logger = logger
        self.logger.log('Database initialized')

    def query(self, sql: str) -> str:
        self.logger.log(f'Executing: {sql}')
        return f'Result: {sql}'


# ============================================================================
# Computations
# ============================================================================


def simple_computation(logger: Inject[Logger]) -> Result[str, int]:
    """Simple computation with single dependency."""
    logger.log('Running simple computation')
    return Success(value=42)


def complex_computation(
    logger: Inject[Logger],
    db: Inject[Database],
) -> Result[str, str]:
    """Complex computation with multiple dependencies."""
    logger.log('Running complex computation')
    result = db.query('SELECT * FROM users')
    return Success(value=result)


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Computation[R, E, T] contract."""
    print('=' * 70)
    print('Contracts Layer: Computation Contract - Basics')
    print('=' * 70)
    print()
    print('Contract: Computation wraps functions with dependency metadata')
    print('Reference: ADR-012 (DI boundaries)')
    print()

    # Example 1: Create Computation from function
    print('Example 1: Create Computation from function')
    comp1 = Computation.from_function(simple_computation)
    print(f'  Computation created: {comp1}')
    print(f'  Dependencies: {list(comp1.dep.keys())}')
    print()

    # Example 2: Run Computation with Injector
    print('Example 2: Run Computation with Injector')
    injector = Injector()
    injector.register(Logger)
    result1 = injector.run(comp1)
    print(f'  Result: {result1.value if result1.is_success() else result1.error}')
    print()

    # Example 3: Complex Computation with multiple dependencies
    print('Example 3: Complex Computation with multiple dependencies')
    comp2 = Computation.from_function(complex_computation)
    print(f'  Dependencies: {list(comp2.dep.keys())}')
    injector.register(Database)
    result2 = injector.run(comp2)
    print(f'  Result: {result2.value if result2.is_success() else result2.error}')
    print()

    # Example 4: Access underlying Effect
    print('Example 4: Computation wraps Effect[R, E, T]')
    print(f'  Has effect attribute: {hasattr(comp1, "effect")}')
    print(f'  Effect type: {type(comp1.effect).__name__}')
    print()

    # Example 5: Composing Computations
    print('Example 5: Composing multiple Computations')

    def step1(logger: Inject[Logger]) -> Result[str, str]:
        logger.log('Step 1: Processing')
        return Success(value='data_from_step1')

    def step2(logger: Inject[Logger], data: str) -> Result[str, str]:
        logger.log(f'Step 2: Got {data}')
        return Success(value=f'{data}_processed')

    comp_step1 = Computation.from_function(step1)
    comp_step2 = Computation.from_function(lambda lg: step2(lg, 'manual_data'))

    print(f'  Step1 dependencies: {list(comp_step1.dep.keys())}')
    print(f'  Step2 dependencies: {list(comp_step2.dep.keys())}')

    result_step1 = injector.run(comp_step1)
    print(
        f'  Step1 result: {result_step1.value if result_step1.is_success() else result_step1.error}'
    )

    result_step2 = injector.run(comp_step2)
    print(
        f'  Step2 result: {result_step2.value if result_step2.is_success() else result_step2.error}'
    )
    print()

    print('=' * 70)
    print('[OK] Computation contract demonstrated')
    print('=' * 70)
    print()
    print('Key Contract Points:')
    print('  - Computation.from_function() wraps functions')
    print('  - Automatically extracts Inject[T] dependencies')
    print('  - .dep contains dependency metadata')
    print('  - .effect contains the underlying Effect')
    print('  - injector.run(Computation) executes with DI')
    print('  - Multiple Computations can share dependencies')
    print('  - Each Computation resolves independently')
    print()
    print('Next: markers_advanced.py for advanced injection patterns')
    print('=' * 70)


if __name__ == '__main__':
    main()
