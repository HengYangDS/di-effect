"""Tests for execution plan compilation and overrides."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from di_effect_core.computation import Computation
from di_effect_core.exceptions import ContractError
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.injector.core import Injector
from di_effect_core.lazy import Lazy
from di_effect_core.markers import Inject
from di_effect_core.result.core import Result

# ============================================================================
# Helpers
# ============================================================================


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


# ============================================================================
# Tests
# ============================================================================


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


def test_execution_plan_strict_rejects_incompatible_plan():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.register(DepC, lambda: DepC())
    with pytest.raises(ContractError) as exc_info:
        injector.run_plan(plan)
    context = dict(exc_info.value.context)
    assert context['plan_id'] == plan.plan_id
    assert context['current_registry_version'] >= context['plan_registry_version']
    assert context['current_graph_version'] >= context['plan_graph_version']
    assert context['alias_mismatch_count'] >= 0
    assert context['registration_mismatch_count'] >= 0
    samples = context['mismatch_samples']
    assert 'alias' in samples
    assert 'registration' in samples


def test_execution_plan_non_strict_allows_incompatible_plan():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.register(DepC, lambda: DepC())
    result = injector.run_plan(plan, strict=False)
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, DepA)
    assert isinstance(dep_b, DepB)


def test_execution_plan_compatibility_report_includes_alias_sample():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.alias(DepA, DepB, override=True)
    report = plan.compatibility_report(
        injector.registry,
        injector.registry.get_global_version(),
        injector.dependency_graph.get_version(),
    )
    assert report['plan_id'] == plan.plan_id
    assert report['alias_mismatch_count'] == 1
    samples = report['mismatch_samples']['alias']
    assert samples
    assert samples[0]['requested'] == 'DepA'
    assert samples[0]['plan_resolved'] == 'DepA'
    assert samples[0]['current_resolved'] == 'DepB'


def test_execution_plan_serialization_includes_plan_id():
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    payload = plan.to_dict()
    assert payload['plan_id'] == plan.plan_id
    assert payload['schema_version'] == 1
    encoded = json.loads(plan.to_json())
    assert encoded['plan_id'] == plan.plan_id
