"""Spec and plan protocol helpers for typing.

Responsibility: Define protocol shapes for specs, plans, and runners so contracts stay explicit.
Usage: Use in type signatures for planning APIs.
Boundary: No execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Protocol
from typing import runtime_checkable

# ============================================================================
# Public API
# ============================================================================


@runtime_checkable
class SpecCompiler[SpecT, PlanT](Protocol):
    """Protocol for compiling specs into plans."""

    def compile_spec(self, spec: SpecT, **kwargs: object) -> PlanT:
        """Compile a spec into a plan."""


@runtime_checkable
class PlanRunner[PlanT, ResultT](Protocol):
    """Protocol for executing plans."""

    def run_plan(self, plan: PlanT, **kwargs: object) -> ResultT:
        """Run a plan and return the result."""


def compile_spec[SpecT, PlanT](
    spec: SpecT,
    compiler: "SpecCompiler",
    **kwargs: object,
) -> PlanT:
    """Compile a spec using a SpecCompiler."""
    return compiler.compile_spec(spec, **kwargs)


def run_plan[PlanT, ResultT](
    plan: PlanT,
    runner: "PlanRunner",
    **kwargs: object,
) -> ResultT:
    """Run a plan using a PlanRunner."""
    return runner.run_plan(plan, **kwargs)
