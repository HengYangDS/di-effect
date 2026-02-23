"""Demo helpers for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime as runtime_module
from di_effect_data.pipeline.plan import compile_spec
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.plan import run_plan
from di_effect_data.pipeline.steps import pipeline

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
    print('[Plan Compilation]')
    print('-' * 70)

    plan = compile_spec(spec)

    print(f'  Pipeline: {plan.name}')
    print(f'  Steps: {len(plan.steps)}')
    print(f'  Metadata: {plan.metadata}')
    print()

    print('  Execution order:')
    for i, step_plan in enumerate(plan.steps, 1):
        print(f'    {i}. {step_plan.name}')
    print()

    return plan


def demonstrate_visualization(spec):
    """Generate visual representation of the pipeline."""
    print('[Visualization]')
    print('-' * 70)

    mermaid = export_mermaid(spec)

    print('  Mermaid diagram:')
    for line in mermaid.split('\n'):
        print(f'    {line}')
    print()

    print('  Tip: Copy this to https://mermaid.live for visual rendering')
    print()


def demonstrate_direct_execution(spec):
    """Execute using high-level runtime (Spec -> Result)."""
    print('[Direct Execution] Using runtime.run()')
    print('-' * 70)

    result = runtime_module.run(
        spec,
        source='database.csv',
        category='A',
        destination='output.csv',
    )

    print(f'  Final result: {result} records loaded')
    print()


def demonstrate_plan_execution(plan):
    """Execute using low-level runner (Plan -> Result)."""
    print('[Plan Execution] Using run_plan()')
    print('-' * 70)

    result = run_plan(
        plan,
        inputs={
            'source': 'database.csv',
            'category': 'A',
            'destination': 'output.csv',
        },
    )

    print(f'  Final result: {result} records loaded')
    print()
