"""Runner for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

from examples.dsl_and_pipelines._spec_plan_runner.demo import build_etl_spec
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_direct_execution
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_plan_compilation
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_plan_execution
from examples.dsl_and_pipelines._spec_plan_runner.demo import demonstrate_visualization

# ============================================================================
# Public API
# ============================================================================


def run_spec_plan_demo() -> None:
    """Demonstrate Spec/Plan/Runner separation."""
    print('=' * 70)
    print('Spec/Plan/Runner - Separation of Concerns')
    print('=' * 70)
    print()

    print('[Step 1] Build PipelineSpec (WHAT)')
    print('-' * 70)
    spec = build_etl_spec()
    print(f'  Created spec: {spec.name}')
    print(f'  Steps: {[step.name for step in spec.steps]}')
    print(f'  Metadata: {spec.metadata}')
    print()

    demonstrate_visualization(spec)

    plan = demonstrate_plan_compilation(spec)

    print('[Step 4] Execute')
    print('=' * 70)
    print()

    demonstrate_direct_execution(spec)
    demonstrate_plan_execution(plan)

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
