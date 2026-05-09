"""Demo helpers for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime.context as runtime_module
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.plan import compile_spec
from di_effect_data.pipeline.plan import run_plan
from di_effect_data.pipeline.plan.render import export_mermaid
from examples._runtime.output import example_output
from examples.dsl_and_pipelines._spec_plan_runner.steps import extract_data
from examples.dsl_and_pipelines._spec_plan_runner.steps import filter_category
from examples.dsl_and_pipelines._spec_plan_runner.steps import load_data
from examples.dsl_and_pipelines._spec_plan_runner.steps import transform_data

# ============================================================================
# Public API
# ============================================================================


def build_etl_spec() -> object:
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


def demonstrate_plan_compilation(spec: object) -> object:
    """Demonstrate compiling spec to execution plan."""
    output = example_output('di-effect.examples.spec_plan_runner')
    output.section('Plan Compilation')

    plan = compile_spec(spec)

    output.kv('Pipeline', plan.name)
    output.kv('Steps', len(plan.steps))
    output.kv('Metadata', plan.metadata)
    output.blank()

    output.info('Execution order:')
    for i, step_plan in enumerate(plan.steps, 1):
        output.info(f'{i}. {step_plan.name}')
    output.blank()

    return plan


def demonstrate_visualization(spec: object) -> None:
    """Generate visual representation of the pipeline."""
    output = example_output('di-effect.examples.spec_plan_runner')
    output.section('Visualization')

    mermaid = export_mermaid(spec)

    output.info('Mermaid diagram:')
    output.block(mermaid)
    output.blank()
    output.info('Tip: Copy this to https://mermaid.live for visual rendering')
    output.blank()


def demonstrate_direct_execution(spec: object) -> None:
    """Execute using high-level runtime (Spec -> Result)."""
    output = example_output('di-effect.examples.spec_plan_runner')
    output.section('Direct Execution (runtime.run)')

    result = runtime_module.run(
        spec,
        source='database.csv',
        category='A',
        destination='output.csv',
    )

    output.info(f'Final result: {result} records loaded')
    output.blank()


def demonstrate_plan_execution(plan: object) -> None:
    """Execute using low-level runner (Plan -> Result)."""
    output = example_output('di-effect.examples.spec_plan_runner')
    output.section('Plan Execution (run_plan)')

    result = run_plan(
        plan,
        inputs={
            'source': 'database.csv',
            'category': 'A',
            'destination': 'output.csv',
        },
    )

    output.info(f'Final result: {result} records loaded')
    output.blank()
