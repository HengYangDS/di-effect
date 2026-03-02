"""Demo helpers for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

import functools

import di_effect_data.runtime as runtime_module
from di_effect_data.pipeline.plan import compile_spec
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.plan import run_plan
from di_effect_data.pipeline.steps import pipeline
from di_effect_stdlib.logging.output import ConsoleOutput
from examples.dsl_and_pipelines._spec_plan_runner.steps import extract_data
from examples.dsl_and_pipelines._spec_plan_runner.steps import filter_category
from examples.dsl_and_pipelines._spec_plan_runner.steps import load_data
from examples.dsl_and_pipelines._spec_plan_runner.steps import transform_data

# ============================================================================
# Public API
# ============================================================================


def build_etl_spec():
    """Build a declarative ETL pipeline spec."""
    return (
        pipeline('etl_pipeline')
        .steps(
            extract_data,
            transform_data,
            filter_category,
            load_data,
        )
        .metadata(
            {
                'owner': 'data-team',
                'schedule': '0 0 * * *',
                'tags': ['etl', 'daily'],
            }
        )
        .build()
    )


def demonstrate_plan_compilation(spec):
    """Demonstrate compiling spec to execution plan."""
    output = _output()
    output.section('Plan Compilation')

    plan = compile_spec(spec)

    output.kv('Pipeline', plan.name)
    output.kv('Steps', len(plan.steps))
    output.kv('Metadata', plan.metadata)
    output.blank()

    output.info('Execution order:')
    for i, step_plan in enumerate(plan.steps, 1):
        output.info('{0}. {1}'.format(i, step_plan.name))
    output.blank()

    return plan


def demonstrate_visualization(spec):
    """Generate visual representation of the pipeline."""
    output = _output()
    output.section('Visualization')

    mermaid = export_mermaid(spec)

    output.info('Mermaid diagram:')
    output.block(mermaid)
    output.blank()
    output.info('Tip: Copy this to https://mermaid.live for visual rendering')
    output.blank()


def demonstrate_direct_execution(spec):
    """Execute using high-level runtime (Spec -> Result)."""
    output = _output()
    output.section('Direct Execution (runtime.run)')

    result = runtime_module.run(
        spec,
        source='database.csv',
        category='A',
        destination='output.csv',
    )

    output.info('Final result: {0} records loaded'.format(result))
    output.blank()


def demonstrate_plan_execution(plan):
    """Execute using low-level runner (Plan -> Result)."""
    output = _output()
    output.section('Plan Execution (run_plan)')

    result = run_plan(
        plan,
        inputs={
            'source': 'database.csv',
            'category': 'A',
            'destination': 'output.csv',
        },
    )

    output.info('Final result: {0} records loaded'.format(result))
    output.blank()


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.spec_plan_runner')
