"""Pipeline Hello World - Simplest Possible Pipeline.

This example demonstrates the absolute minimum required to create and run a pipeline:
- Define a simple step function
- Build a PipelineSpec
- Execute the pipeline

This is your "Hello World" for understanding di-effect's Pipeline DSL.

Run: python -m examples.dsl_and_pipelines.pipeline_hello_world
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime as runtime_module
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Step Definition
# ============================================================================


@step
def greet(name: str) -> str:
    """A simple step that greets someone.

    This is the most basic building block of a pipeline - a pure function
    decorated with @step.

    Returns:
        str: Greeting message.
    """
    return f'Hello, {name}!'


@step
def make_enthusiastic(message: str) -> str:
    """Another simple step that adds enthusiasm.

    Notice: This step depends on the output of the previous step.
    di-effect automatically detects this dependency from the type signature.

    Returns:
        str: Enthusiastic message.
    """
    return message + ' Welcome to di-effect pipelines!'


# ============================================================================
# Pipeline Construction
# ============================================================================


def build_hello_pipeline():
    """Build the simplest possible pipeline.

    The pipeline DSL uses a fluent API:
    1. pipeline('name') - Start building a pipeline
    2. .steps(...) - Add steps to the pipeline
    3. .build() - Finalize and return the PipelineSpec

    Returns:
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
    output = ConsoleOutput('di-effect.examples.pipeline_hello_world')
    output.section('Pipeline Hello World - The Simplest Pipeline')
    output.blank()

    # Step 1: Build the pipeline specification
    output.info('[1] Building pipeline specification...')
    spec = build_hello_pipeline()
    output.kv('Pipeline', spec.name)
    output.kv('Steps', '{0} step(s)'.format(len(spec.steps)))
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


if __name__ == '__main__':
    raise SystemExit(main())
