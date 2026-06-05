"""Core Computation basics example.

Responsibility:
    Demonstrate ``Computation`` metadata and injector execution.
Usage:
    Run with ``di-effect repo workflow examples --example examples.core.effects.computation_basics``.
Boundary:
    Core computation and DI integration only; pipeline scheduling stays in data examples.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_core.computation.core import Computation
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from examples._runtime.output import example_output

# ============================================================================
# Public API
# ============================================================================


class Logger:
    """Logging service."""

    def log(self, msg: str) -> None:
        """Emit a log message via the shared output channel."""
        example_output('di-effect.examples.core.effects.computation_basics').info(
            '[LOG] {log_message}', log_message=msg
        )


class Database:
    """Database service."""

    def __init__(self, logger: Inject[Logger]) -> None:
        """Initialize the database service and log startup."""
        self.logger = logger
        self.logger.log('Database initialized')

    def query(self, sql: str) -> str:
        """Execute a SQL query and return the demo result payload."""
        self.logger.log(f'Executing: {sql}')
        return f'Result: {sql}'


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
    result = db.query(build_select_sql('users', ['*']))
    return Success(value=result)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Demonstrate Computation[R, E, T] contract."""
    output = example_output('di-effect.examples.core.effects.computation_basics')
    output.section('Core Computation: Basics')
    output.blank()
    output.info('Contract: Computation wraps functions with dependency metadata')
    output.info('Reference: ADR-012 (DI boundaries)')
    output.blank()

    # Example 1: Create Computation from function
    output.section('Example 1: Create Computation from function', char='-')
    comp1 = Computation.from_function(simple_computation)
    output.kv('Computation created', comp1)
    output.kv('Dependencies', list(comp1.dep.keys()))
    output.blank()

    # Example 2: Run Computation with Injector
    output.section('Example 2: Run Computation with Injector', char='-')
    injector = Injector()
    injector.register(Logger)
    result1 = injector.run(comp1)
    output.kv('Result', result1.value if result1.is_success() else result1.error)
    output.blank()

    # Example 3: Complex Computation with multiple dependencies
    output.section('Example 3: Complex Computation with multiple dependencies', char='-')
    comp2 = Computation.from_function(complex_computation)
    output.kv('Dependencies', list(comp2.dep.keys()))
    injector.register(Database)
    result2 = injector.run(comp2)
    output.kv('Result', result2.value if result2.is_success() else result2.error)
    output.blank()

    # Example 4: Access underlying Effect
    output.section('Example 4: Computation wraps Effect[R, E, T]', char='-')
    output.kv('Has effect attribute', hasattr(comp1, 'effect'))
    output.kv('Effect type', type(comp1.effect).__name__)
    output.blank()

    # Example 5: Composing Computations
    output.section('Example 5: Composing multiple Computations', char='-')

    def step1(logger: Inject[Logger]) -> Result[str, str]:
        """Emit the first example pipeline step payload."""
        logger.log('Step 1: Processing')
        return Success(value='data_from_step1')

    def step2(logger: Inject[Logger], data: str) -> Result[str, str]:
        """Emit the second example pipeline step payload."""
        logger.log(f'Step 2: Got {data}')
        return Success(value=f'{data}_processed')

    def manual_step2(logger: Inject[Logger]) -> Result[str, str]:
        """Bind example data while preserving explicit injection metadata."""
        return step2(logger, 'manual_data')

    comp_step1 = Computation.from_function(step1)
    comp_step2 = Computation.from_function(manual_step2)

    output.kv('Step1 dependencies', list(comp_step1.dep.keys()))
    output.kv('Step2 dependencies', list(comp_step2.dep.keys()))

    result_step1 = injector.run(comp_step1)
    output.kv(
        'Step1 result',
        result_step1.value if result_step1.is_success() else result_step1.error,
    )

    result_step2 = injector.run(comp_step2)
    output.kv(
        'Step2 result',
        result_step2.value if result_step2.is_success() else result_step2.error,
    )
    output.blank()

    output.section('Computation contract demonstrated')
    output.blank()
    output.section('Key Contract Points')
    output.info('Computation.from_function() wraps functions')
    output.info('Automatically extracts Inject[T] dependencies')
    output.info('.dep contains dependency metadata')
    output.info('.effect contains the underlying Effect')
    output.info('injector.run(Computation) executes with DI')
    output.info('Multiple Computations can share dependencies')
    output.info('Each Computation resolves independently')
    output.blank()
    output.info('Next: advanced/markers.py for advanced injection patterns')
    output.section('End')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
