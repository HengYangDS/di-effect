"""Demo helpers for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.plan.compiler import compile_pipeline
from di_effect_data.pipeline.plan.render import export_mermaid
from di_effect_data.pipeline.plan.runner import DEFAULT_PIPELINE_RUNNER
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from examples._runtime.output import example_output
from examples.pipeline_dsl._spec_plan_runner.steps import extract_data
from examples.pipeline_dsl._spec_plan_runner.steps import filter_category
from examples.pipeline_dsl._spec_plan_runner.steps import load_data
from examples.pipeline_dsl._spec_plan_runner.steps import transform_data

# ============================================================================
# Public API
# ============================================================================


def build_etl_spec() -> object:
    """Build a declarative ETL pipeline spec."""
    return (
        pipeline("etl_pipeline")
        .steps(
            extract_data,
            transform_data,
            filter_category,
            load_data,
        )
        .metadata(
            {
                "ownership.team": "data-platform",
                "schedule.cron": "0 0 * * *",
                "pipeline.tags": ["etl", "daily"],
            }
        )
        .build()
    )


def demonstrate_plan_compilation(spec: object) -> object:
    """Demonstrate compiling spec to execution plan."""
    output = example_output("di-effect.examples.spec_plan_runner")
    output.section("Plan Compilation")

    plan = compile_pipeline(spec)

    output.kv("Pipeline", plan.spec.name)
    output.kv("Steps", len(plan.ordered_steps()))
    output.kv("Metadata", dict(plan.spec.metadata))
    output.blank()

    output.info("Execution order:")
    for i, step_plan in enumerate(plan.ordered_steps(), 1):
        output.info(f"{i}. {step_plan.name}")
    output.blank()

    return plan


def demonstrate_visualization(spec: object) -> None:
    """Generate visual representation of the pipeline."""
    output = example_output("di-effect.examples.spec_plan_runner")
    output.section("Visualization")

    mermaid = export_mermaid(spec)

    output.info("Mermaid diagram:")
    output.block(mermaid)
    output.blank()
    output.info("Tip: Copy this to https://mermaid.live for visual rendering")
    output.blank()


def demonstrate_direct_execution(spec: object) -> None:
    """Execute using the current local step runtime (Spec -> Results)."""
    output = example_output("di-effect.examples.spec_plan_runner")
    output.section("Local Step Execution (run_pipeline_locally)")
    output.info("Local step execution uses explicit Param overrides for each step input.")

    results = run_pipeline_locally(
        spec,
        overrides=_execution_inputs(),
    )

    output.info(f"Final result: {results['load_data'].unwrap()} records loaded")
    output.blank()


def demonstrate_plan_execution(plan: object) -> None:
    """Execute using low-level runner (Plan -> Results)."""
    output = example_output("di-effect.examples.spec_plan_runner")
    output.section("Plan Execution (DEFAULT_PIPELINE_RUNNER.run_plan)")
    output.info("The low-level runner receives the compiled plan plus the same Param overrides.")

    results = DEFAULT_PIPELINE_RUNNER.run_plan(
        plan,
        overrides=_execution_inputs(),
    )

    output.info(f"Final result: {results['load_data'].unwrap()} records loaded")
    output.blank()


# ============================================================================
# Private Helpers
# ============================================================================


def _execution_inputs() -> dict[str, object]:
    """Return explicit injection inputs for local plan execution."""
    raw_records = [
        {"id": 1, "value": 100, "category": "A"},
        {"id": 2, "value": 200, "category": "B"},
        {"id": 3, "value": 150, "category": "A"},
    ]
    transformed_records = [{**record, "doubled": record["value"] * 2} for record in raw_records]
    filtered_records = [record for record in transformed_records if record["category"] == "A"]
    return {
        "source": "database.csv",
        "raw_records": raw_records,
        "transformed_records": transformed_records,
        "filtered_records": filtered_records,
        "category": "A",
        "destination": "output.csv",
    }
