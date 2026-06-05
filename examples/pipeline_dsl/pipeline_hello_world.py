"""Pipeline Hello World - Simplest Possible Pipeline.

This example demonstrates the minimum required to create and run a local pipeline step:
- Define a simple step function with an explicit Param dependency
- Build a PipelineSpec
- Execute the pipeline locally with explicit inputs

This is your "Hello World" for understanding di-effect's Pipeline DSL.

Run: di-effect repo workflow examples
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.markers.injection import Param
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples._runtime.output import example_module_output

# ============================================================================
# Public API
# ============================================================================


@step
def greet(name: Param[str]) -> str:
    """Return a greeting from the smallest possible pipeline step."""
    return f'Hello, {name}!'


def build_hello_pipeline() -> PipelineSpec:
    """Build the simplest possible pipeline.

    The pipeline DSL uses explicit builder construction:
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
    results = run_pipeline_locally(spec, overrides={'name': 'World'})
    output.kv('Result', results['greet'].unwrap())
    output.blank()

    # Step 3: Run again with different input
    output.info('[3] Running pipeline with name="Developer"...')
    results = run_pipeline_locally(spec, overrides={'name': 'Developer'})
    output.kv('Result', results['greet'].unwrap())
    output.blank()

    output.section('Key Takeaways')
    output.info('1. Use @step with explicit Param[...] inputs')
    output.info('2. Use pipeline().steps(...).build() to create a PipelineSpec')
    output.info('3. Use run_pipeline_locally(spec, overrides={...}) for local step execution')
    output.info('4. Use explicit inputs/outputs for graph wiring in multi-step specs')
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
