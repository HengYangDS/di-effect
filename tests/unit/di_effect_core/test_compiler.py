"""Tests for execution plan compilation and overrides."""

from di_effect_core.computation import Computation
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.injector import Injector
from di_effect_core.lazy import Lazy
from di_effect_core.markers import Inject
from di_effect_core.result.core import Result


class DepA:
    pass


class DepB:
    pass


class DepC:
    pass


class DepD:
    pass


def handler(dep_a: Inject[DepA], dep_b: Inject[DepB]) -> Result[Exception, tuple]:
    return Result.success((dep_a, dep_b))


def lazy_handler(dep_a: Lazy[Inject[DepA]], dep_b: Inject[DepB]) -> Result[Exception, tuple]:
    return Result.success((dep_a, dep_b))


def dynamic_handler(dep_a: Inject[DepA], dep_c: Inject[DepC]) -> Result[Exception, tuple]:
    return Result.success((dep_a, dep_c))


def dynamic_multi_handler(
    dep_a: Inject[DepA],
    dep_c: Inject[DepC],
    dep_d: Inject[DepD],
) -> Result[Exception, tuple]:
    return Result.success((dep_a, dep_c, dep_d))


def _build_injector() -> Injector:
    injector = Injector()
    injector.register(DepA, lambda: DepA())
    injector.register(DepB, lambda: DepB())
    return injector


def test_execution_plan_run_without_overrides():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    result = injector.run_plan(plan)
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, DepA)
    assert isinstance(dep_b, DepB)


def test_execution_plan_run_with_overrides():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    override_b = DepB()
    result = injector.run_plan(plan, overrides={'dep_b': override_b})
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, DepA)
    assert dep_b is override_b


def test_execution_plan_run_with_lazy_override():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(lazy_handler))
    override_a = object()
    result = injector.run_plan(plan, overrides={'dep_a': override_a})
    dep_a, dep_b = result.unwrap()
    assert dep_a is override_a
    assert isinstance(dep_b, DepB)


def test_execution_plan_run_with_lazy_dep_and_overrides():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(lazy_handler))
    override_b = DepB()
    result = injector.run_plan(plan, overrides={'dep_b': override_b})
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, Lazy)
    assert dep_b is override_b


def test_execution_plan_run_with_dynamic_dep_raises():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(dynamic_handler))
    try:
        injector.run_plan(plan)
    except DependencyNotFoundError:
        pass
    else:
        raise AssertionError('Expected DependencyNotFoundError')


def test_execution_plan_run_with_dynamic_dep_overrides():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(dynamic_multi_handler))
    override_c = DepC()
    try:
        injector.run_plan(plan, overrides={'dep_c': override_c})
    except DependencyNotFoundError:
        pass
    else:
        raise AssertionError('Expected DependencyNotFoundError')
