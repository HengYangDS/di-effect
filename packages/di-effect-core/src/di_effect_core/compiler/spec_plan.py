"""Spec and plan protocol helpers for typing.

Responsibility: Define protocol shapes for specs, plans, and runners so contracts stay explicit.
Usage: Use in type signatures for planning APIs.
Boundary: No execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TypeVar

from typing_extensions import Protocol
from typing_extensions import runtime_checkable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PlanRunner',
    'SpecCompiler',
    'compile_spec',
    'run_plan',
]

# ============================================================================
# Types and Constants
# ============================================================================

SpecT_contra = TypeVar('SpecT_contra', contravariant=True)
PlanT_co = TypeVar('PlanT_co', covariant=True)
PlanT_contra = TypeVar('PlanT_contra', contravariant=True)
ResultT_co = TypeVar('ResultT_co', covariant=True)
SpecT = TypeVar('SpecT')
PlanT = TypeVar('PlanT')
ResultT = TypeVar('ResultT')

# ============================================================================
# Protocols
# ============================================================================


@runtime_checkable
class SpecCompiler(Protocol[SpecT_contra, PlanT_co]):
    """Protocol for compiling specs into plans."""

    def compile_spec(self, spec: SpecT_contra, **kwargs: object) -> PlanT_co:
        """Compile a spec into a plan.

        Args:
            spec (SpecT_contra): Spec object to compile.
            **kwargs (object): Compiler-specific options.

        Returns:
            PlanT_co: Compiled plan instance.
        """


@runtime_checkable
class PlanRunner(Protocol[PlanT_contra, ResultT_co]):
    """Protocol for executing plans."""

    def run_plan(self, plan: PlanT_contra, **kwargs: object) -> ResultT_co:
        """Run a plan and return the result.

        Args:
            plan (PlanT_contra): Plan object to execute.
            **kwargs (object): Runner-specific options.

        Returns:
            ResultT_co: Execution result.
        """


# ============================================================================
# Public API
# ============================================================================


def compile_spec(
    spec: SpecT,
    compiler: SpecCompiler[SpecT, PlanT],
    **kwargs: object,
) -> PlanT:
    """Compile a spec using a SpecCompiler.

    Args:
        spec (SpecT): Spec object to compile.
        compiler (SpecCompiler[SpecT, PlanT]): Compiler implementing the SpecCompiler protocol.
        **kwargs (object): Additional options forwarded to the compiler.

    Returns:
        PlanT: Compiled plan.
    """
    return compiler.compile_spec(spec, **kwargs)


def run_plan(
    plan: PlanT,
    runner: PlanRunner[PlanT, ResultT],
    **kwargs: object,
) -> ResultT:
    """Run a plan using a PlanRunner.

    Args:
        plan (PlanT): Plan object to execute.
        runner (PlanRunner[PlanT, ResultT]): Runner implementing the PlanRunner protocol.
        **kwargs (object): Additional options forwarded to the runner.

    Returns:
        ResultT: Result of plan execution.
    """
    return runner.run_plan(plan, **kwargs)
