"""Spec/Plan/Runner protocol helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import TypeVar

from typing_extensions import Protocol
from typing_extensions import runtime_checkable

__all__ = [
    'PlanRunner',
    'SpecCompiler',
    'compile_spec',
    'run_plan',
]

SpecT = TypeVar('SpecT')
PlanT = TypeVar('PlanT')
ResultT = TypeVar('ResultT')


@runtime_checkable
class SpecCompiler(Protocol[SpecT, PlanT]):
    """Protocol for compiling specs into plans."""

    def compile_spec(self, spec: SpecT, **kwargs) -> PlanT:
        ...


@runtime_checkable
class PlanRunner(Protocol[PlanT, ResultT]):
    """Protocol for executing plans."""

    def run_plan(self, plan: PlanT, **kwargs) -> ResultT:
        ...


def compile_spec(spec: SpecT, compiler: SpecCompiler[SpecT, PlanT], **kwargs) -> PlanT:
    """Compile a spec using the provided compiler."""
    return compiler.compile_spec(spec, **kwargs)


def run_plan(plan: PlanT, runner: PlanRunner[PlanT, ResultT], **kwargs) -> ResultT:
    """Run a plan using the provided runner."""
    return runner.run_plan(plan, **kwargs)
