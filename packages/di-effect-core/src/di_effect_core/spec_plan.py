"""Spec and plan protocol helpers for typing.

Responsibility: Define protocol shapes for specs, plans, and runners.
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

    def compile_spec(self, spec: SpecT_contra, **kwargs) -> PlanT_co: ...


@runtime_checkable
class PlanRunner(Protocol[PlanT_contra, ResultT_co]):
    """Protocol for executing plans."""

    def run_plan(self, plan: PlanT_contra, **kwargs) -> ResultT_co: ...


# ============================================================================
# Public API
# ============================================================================


def compile_spec(spec: SpecT, compiler: SpecCompiler[SpecT, PlanT], **kwargs) -> PlanT:
    """Compile a spec using the provided compiler."""
    return compiler.compile_spec(spec, **kwargs)


def run_plan(plan: PlanT, runner: PlanRunner[PlanT, ResultT], **kwargs) -> ResultT:
    """Run a plan using the provided runner."""
    return runner.run_plan(plan, **kwargs)
