"""Tests for spec/plan protocol helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.compiler.spec_plan import PlanRunner
from di_effect_core.compiler.spec_plan import SpecCompiler
from di_effect_core.compiler.spec_plan import compile_spec
from di_effect_core.compiler.spec_plan import run_plan

# ============================================================================
# Helpers
# ============================================================================


class _Compiler:
    def __init__(self, suffix: str) -> None:
        self.suffix = suffix

    def compile_spec(self, spec: str, **kwargs) -> str:
        extra = kwargs.get('extra', '')
        return f'{spec}{self.suffix}{extra}'


class _Runner:
    def run_plan(self, plan: str, **kwargs) -> str:
        prefix = kwargs.get('prefix', '')
        return f'{prefix}{plan}'


# ============================================================================
# Tests
# ============================================================================


def test_compile_spec_and_run_plan_helpers():
    compiler = _Compiler(suffix=':plan')
    runner = _Runner()
    plan = compile_spec('spec', compiler, extra='!')
    result = run_plan(plan, runner, prefix='run:')
    assert result == 'run:spec:plan!'


def test_protocol_runtime_checks():
    assert isinstance(_Compiler(suffix=''), SpecCompiler)
    assert isinstance(_Runner(), PlanRunner)


def test_protocol_stub_methods_execute():
    assert SpecCompiler.compile_spec(object(), 'spec') is None
    assert PlanRunner.run_plan(object(), 'plan') is None
