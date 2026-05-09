"""Spec/Plan/Runner - Separation of Concerns.

This example demonstrates the core di-effect pattern:
- Spec: Declarative "what to do" (portable, serializable)
- Plan: Compiled "how to do it" (optimized, validated)
- Runner: Execution engine "do it" (runtime-specific)

This separation enables:
- Testing specs without execution
- Multiple runtime targets (local, Airflow, Dagster)
- Compile-time validation and optimization

Run: di-effect repo workflow examples
"""

# ============================================================================
# Imports
# ============================================================================

from examples.dsl_and_pipelines._spec_plan_runner.runner import run_spec_plan_demo

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Demonstrate Spec/Plan/Runner separation."""
    run_spec_plan_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    main()
