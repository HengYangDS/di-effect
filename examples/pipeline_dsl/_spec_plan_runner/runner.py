"""Runner for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

from examples._runtime.output import example_module_output
from examples.pipeline_dsl._spec_plan_runner.demo import build_etl_spec
from examples.pipeline_dsl._spec_plan_runner.demo import demonstrate_direct_execution
from examples.pipeline_dsl._spec_plan_runner.demo import demonstrate_plan_compilation
from examples.pipeline_dsl._spec_plan_runner.demo import demonstrate_plan_execution
from examples.pipeline_dsl._spec_plan_runner.demo import demonstrate_visualization

# ============================================================================
# Public API
# ============================================================================


def run_spec_plan_demo() -> int:
    """Demonstrate Spec/Plan/Runner separation."""
    output = example_module_output(__name__)
    output.section('Spec/Plan/Runner - Separation of Concerns')
    output.blank()

    output.section('Step 1: Build PipelineSpec (WHAT)')
    spec = build_etl_spec()
    output.kv('Created spec', spec.name)
    output.kv('Steps', [step.name for step in spec.steps])
    output.kv('Metadata', spec.metadata)
    output.blank()

    demonstrate_visualization(spec)

    plan = demonstrate_plan_compilation(spec)

    output.section('Step 4: Execute')
    output.blank()

    demonstrate_direct_execution(spec)
    demonstrate_plan_execution(plan)

    output.section('Key Takeaways')
    output.info('1. Spec = Declarative description (WHAT)')
    output.info('- Serializable and portable')
    output.info('- Can be saved/loaded')
    output.info('- Runtime-independent')
    output.blank()
    output.info('2. Plan = Compiled execution plan (HOW)')
    output.info('- Validated and optimized')
    output.info('- Execution order determined')
    output.info('- Ready for runtime')
    output.blank()
    output.info('3. Runner = Local step execution (DO IT)')
    output.info('- run_pipeline_locally(spec) - High-level')
    output.info('- DEFAULT_PIPELINE_RUNNER.run_plan(plan) - Low-level')
    output.info('- Executes local step computations with explicit Param overrides')
    output.info('- Provider adapters consume compiled projections')
    output.blank()
    output.info('4. This separation enables:')
    output.info('- Testing without execution')
    output.info('- Runtime-independent projection payloads')
    output.info('- Compile-time validation')
    output.info('- Pipeline visualization')
    return 0
