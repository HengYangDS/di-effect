"""
Spec/Plan/Runner - Separation of Concerns

This example demonstrates the core di-effect pattern:
- Spec: Declarative "what to do" (portable, serializable)
- Plan: Compiled "how to do it" (optimized, validated)
- Runner: Execution engine "do it" (runtime-specific)

This separation enables:
- Testing specs without execution
- Multiple runtime targets (local, Airflow, Dagster)
- Compile-time validation and optimization

Run: python -m examples.dsl_and_pipelines.spec_plan_runner
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.runtime as runtime_module
from di_effect_data.pipeline.plan import compile_spec
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.plan import run_plan
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step

# ============================================================================
# Step Definitions - ETL Pipeline
# ============================================================================


@step
def extract_data(source: str) -> list[dict]:
    """Extract data from source."""
    print(f'  [Extract] Reading from {source}')
    # Simulate data extraction
    return [
        {'id': 1, 'value': 100, 'category': 'A'},
        {'id': 2, 'value': 200, 'category': 'B'},
        {'id': 3, 'value': 150, 'category': 'A'},
    ]


@step
def transform_data(records: list[dict]) -> list[dict]:
    """Transform data by adding computed field."""
    print(f'  [Transform] Processing {len(records)} records')
    return [{**record, 'doubled': record['value'] * 2} for record in records]


@step
def filter_category(records: list[dict], category: str) -> list[dict]:
    """Filter records by category."""
    filtered = [r for r in records if r['category'] == category]
    print(f'  [Filter] Filtered to {len(filtered)} records (category={category})')
    return filtered


@step
def load_data(records: list[dict], destination: str) -> int:
    """Load data to destination."""
    print(f'  [Load] Writing {len(records)} records to {destination}')
    for record in records:
        print(f'    - {record}')
    return len(records)


# ============================================================================
# Spec Construction (Declarative)
# ============================================================================


def build_etl_spec():
    """
    Build ETL pipeline specification.

    This is DECLARATIVE - it describes WHAT the pipeline does,
    not HOW to execute it.

    The spec is:
    - Serializable (can be saved/loaded)
    - Portable (works on any runtime)
    - Testable (can validate without running)
    """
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
                'schedule': '0 0 * * *',  # Daily at midnight
                'tags': ['etl', 'daily'],
            }
        )
        .build()
    )


# ============================================================================
# Plan Compilation (Optimization)
# ============================================================================


def demonstrate_plan_compilation(spec):
    """
    Demonstrate compiling spec to execution plan.

    The plan is:
    - Validated (checks for errors)
    - Optimized (execution order determined)
    - Runtime-specific (prepared for execution)
    """
    print('[Plan Compilation]')
    print('-' * 70)

    # Compile spec to plan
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


# ============================================================================
# Visual Representation
# ============================================================================


def demonstrate_visualization(spec):
    """Generate visual representation of the pipeline."""
    print('[Visualization]')
    print('-' * 70)

    # Export to Mermaid diagram format
    mermaid = export_mermaid(spec)

    print('  Mermaid diagram:')
    for line in mermaid.split('\n'):
        print(f'    {line}')
    print()

    print('  Tip: Copy this to https://mermaid.live for visual rendering')
    print()


# ============================================================================
# Execution (Runtime)
# ============================================================================


def demonstrate_direct_execution(spec):
    """
    Execute using high-level runtime (Spec → Result).

    This is the simplest way to run a pipeline.
    """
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
    """
    Execute using low-level runner (Plan → Result).

    This gives more control over execution.
    """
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


# ============================================================================
# Main
# ============================================================================


def main():
    """Demonstrate Spec/Plan/Runner separation."""

    print('=' * 70)
    print('Spec/Plan/Runner - Separation of Concerns')
    print('=' * 70)
    print()

    # =========================================================================
    # Step 1: Build Spec (Declarative)
    # =========================================================================

    print('[Step 1] Build PipelineSpec (WHAT)')
    print('-' * 70)
    spec = build_etl_spec()
    print(f'  Created spec: {spec.name}')
    print(f'  Steps: {[s.name for s in spec.steps]}')
    print(f'  Metadata: {spec.metadata}')
    print()

    # =========================================================================
    # Step 2: Visualize
    # =========================================================================

    demonstrate_visualization(spec)

    # =========================================================================
    # Step 3: Compile to Plan (HOW)
    # =========================================================================

    plan = demonstrate_plan_compilation(spec)

    # =========================================================================
    # Step 4: Execute (DO IT)
    # =========================================================================

    print('[Step 4] Execute')
    print('=' * 70)
    print()

    # Method 1: Direct execution (spec → result)
    demonstrate_direct_execution(spec)

    # Method 2: Plan execution (plan → result)
    demonstrate_plan_execution(plan)

    # =========================================================================
    # Summary
    # =========================================================================

    print('=' * 70)
    print('Key Takeaways:')
    print('  1. Spec = Declarative description (WHAT)')
    print('     - Serializable and portable')
    print('     - Can be saved/loaded')
    print('     - Runtime-independent')
    print()
    print('  2. Plan = Compiled execution plan (HOW)')
    print('     - Validated and optimized')
    print('     - Execution order determined')
    print('     - Ready for runtime')
    print()
    print('  3. Runner = Execution engine (DO IT)')
    print('     - runtime.run(spec) - High-level')
    print('     - run_plan(plan) - Low-level')
    print('     - Can target different runtimes (local, Airflow, Dagster)')
    print()
    print('  4. This separation enables:')
    print('     - Testing without execution')
    print('     - Multiple runtime targets')
    print('     - Compile-time validation')
    print('     - Pipeline visualization')
    print('=' * 70)


if __name__ == '__main__':
    main()
