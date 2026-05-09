"""Pipeline Hello World - Simplest Possible Pipeline.

This example demonstrates the absolute minimum required to create and run a pipeline:
- Define a simple step function
- Build a PipelineSpec
- Execute the pipeline

This is your "Hello World" for understanding di-effect's Pipeline DSL.

Run: di-effect repo workflow examples
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime.context as runtime_module
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples._runtime.output import example_module_output

# ============================================================================
# Public API
# ============================================================================


@step
def greet(name: str) -> str:
    """Return a greeting from the smallest possible pipeline step."""
    return f'Hello, {name}!'


@step
def make_enthusiastic(message: str) -> str:
    """Add enthusiasm to the previous pipeline step output."""
    return message + ' Welcome to di-effect pipelines!'


def build_hello_pipeline() -> PipelineSpec:
    """Build the simplest possible pipeline.

    The pipeline DSL uses a fluent API:
    1. pipeline('name') - Start building a pipeline
    2. .steps(...) - Add steps to the pipeline
    3. .build() - Finalize and return the PipelineSpec

    Result:
        PipelineSpec: Compiled pipeline specification.
    """
    return (
        pipeline('hello_world')
        .steps(
            greet,
            make_enthusiastic,
        )
        .build()
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the hello world pipeline."""
    output = example_module_output(__name__)
    output.section('Pipeline Hello World - The Simplest Pipeline')
    output.blank()

    # Step 1: Build the pipeline specification
    output.info('[1] Building pipeline specification...')
    spec = build_hello_pipeline()
    output.kv('Pipeline', spec.name)
    output.kv('Steps', f'{len(spec.steps)} step(s)')
    output.blank()

    # Step 2: Run the pipeline with input arguments
    output.info('[2] Running pipeline with name="World"...')
    result = runtime_module.run(spec, name='World')
    output.kv('Result', result)
    output.blank()

    # Step 3: Run again with different input
    output.info('[3] Running pipeline with name="Developer"...')
    result = runtime_module.run(spec, name='Developer')
    output.kv('Result', result)
    output.blank()

    output.section('Key Takeaways')
    output.info('1. Use @step decorator to mark functions as pipeline steps')
    output.info('2. Use pipeline().steps(...).build() to create a PipelineSpec')
    output.info('3. Use runtime.run(spec, **inputs) to execute')
    output.info('4. Steps are automatically wired based on type signatures')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
