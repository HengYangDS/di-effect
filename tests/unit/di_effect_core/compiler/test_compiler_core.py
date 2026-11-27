"""Tests for execution plan compilation and overrides."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.compiler.core import _DependencySnapshot
from di_effect_core.compiler.core import compile_execution_plan
from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.maps.backend import MapBackendSelection
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.runtime.maps.backend import select_map_backend
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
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


def _build_injector(selection: MapBackendSelection | None = None) -> Injector:
    """Build injector."""
    injector = Injector(map_backend_selection=selection)
    injector.register(TypeKey(DepA), DepA)
    injector.register(TypeKey(DepB), DepB)
    return injector


# ============================================================================
# Tests
# ============================================================================


def test_execution_plan_run_without_overrides() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    result = injector.run_plan(plan)
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, DepA)
    assert isinstance(dep_b, DepB)


def test_execution_plan_run_with_overrides() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    override_b = DepB()
    result = injector.run_plan(plan, overrides={"dep_b": override_b})
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, DepA)
    assert dep_b is override_b


def test_execution_plan_run_with_lazy_override() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(lazy_handler))
    override_a = object()
    result = injector.run_plan(plan, overrides={"dep_a": override_a})
    dep_a, dep_b = result.unwrap()
    assert dep_a is override_a
    assert isinstance(dep_b, DepB)


def test_execution_plan_run_with_lazy_dep_and_overrides() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(lazy_handler))
    override_b = DepB()
    result = injector.run_plan(plan, overrides={"dep_b": override_b})
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, Lazy)
    assert dep_b is override_b


def test_execution_plan_run_with_dynamic_dep_raises() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(dynamic_handler))
    try:
        injector.run_plan(plan)
    except DependencyNotFoundError:
        pass
    else:
        raise AssertionError("Expected DependencyNotFoundError")


def test_execution_plan_run_with_dynamic_dep_overrides() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(dynamic_multi_handler))
    override_c = DepC()
    try:
        injector.run_plan(plan, overrides={"dep_c": override_c})
    except DependencyNotFoundError:
        pass
    else:
        raise AssertionError("Expected DependencyNotFoundError")


def test_execution_plan_strict_rejects_incompatible_plan() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.register(TypeKey(DepC), DepC)
    with pytest.raises(ContractError) as exc_info:
        injector.run_plan(plan)
    context = dict(exc_info.value.context)
    assert context["plan_id"] == plan.plan_id
    assert context["current_registry_version"] >= context["plan_registry_version"]
    assert context["current_graph_version"] >= context["plan_graph_version"]
    assert context["alias_mismatch_count"] >= 0
    assert context["registration_mismatch_count"] >= 0
    samples = context["mismatch_samples"]
    assert "alias" in samples
    assert "registration" in samples


def test_execution_plan_non_strict_allows_incompatible_plan() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.register(TypeKey(DepC), DepC)
    result = injector.run_plan(plan, strict=False)
    dep_a, dep_b = result.unwrap()
    assert isinstance(dep_a, DepA)
    assert isinstance(dep_b, DepB)


def test_execution_plan_compatibility_report_includes_alias_sample() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.alias(TypeKey(DepA), TypeKey(DepB), override=True)
    report = plan.compatibility_report(
        injector.registry,
        injector.registry.get_global_version(),
        injector.dependency_graph.get_version(),
    )
    assert report["plan_id"] == plan.plan_id
    assert report["alias_mismatch_count"] == 1
    samples = report["mismatch_samples"]["alias"]
    assert samples
    assert samples[0]["requested"] == "DepA"
    assert samples[0]["plan_resolved"] == "DepA"
    assert samples[0]["current_resolved"] == "DepB"


def test_execution_plan_snapshot_samples_limit_zero() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    alias_samples, registration_samples = plan._snapshot_mismatch_samples(
        injector.registry,
        limit=0,
    )
    assert alias_samples == []
    assert registration_samples == []


def test_execution_plan_snapshot_alias_samples() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.alias(TypeKey(DepA), TypeKey(DepB), override=True)
    alias_samples, registration_samples = plan._snapshot_mismatch_samples(
        injector.registry,
        limit=1,
    )
    assert alias_samples
    assert registration_samples == []


def test_execution_plan_snapshot_alias_samples_limit() -> None:
    injector = _build_injector()
    comp = Computation.from_function(handler)
    snapshots = (
        _DependencySnapshot(
            requested=TypeKey(DepA),
            resolved=TypeKey(DepB),
            version=1,
        ),
        _DependencySnapshot(
            requested=TypeKey(DepB),
            resolved=TypeKey(DepA),
            version=1,
        ),
    )
    plan = ExecutionPlan(
        plan_id="plan-limit",
        computation=comp,
        dependencies=(),
        precompiled=(),
        lazy=(),
        dynamic=(),
        dep_snapshot=snapshots,
        registry_version=injector.registry.get_global_version(),
        graph_version=injector.dependency_graph.get_version(),
    )
    alias_samples, _registration_samples = plan._snapshot_mismatch_samples(
        injector.registry,
        limit=1,
    )
    assert len(alias_samples) == 1


def test_execution_plan_snapshot_registration_samples() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    injector.register(TypeKey(DepA), DepA, override=True)
    alias_samples, registration_samples = plan._snapshot_mismatch_samples(
        injector.registry,
        limit=1,
    )
    assert registration_samples
    assert alias_samples == []


def test_execution_plan_snapshot_skips_unknown_registration() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(dynamic_handler))
    alias_samples, registration_samples = plan._snapshot_mismatch_samples(
        injector.registry,
        limit=1,
    )
    assert alias_samples == []
    assert registration_samples == []


def test_execution_plan_is_not_compatible_with_graph_mismatch() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    graph_version = injector.dependency_graph.get_version() + 1
    assert (
        plan.is_compatible(
            injector.registry,
            injector.registry.get_global_version(),
            graph_version,
        )
        is False
    )


def test_compile_execution_plan_handles_invalid_dep_type() -> None:
    injector = _build_injector()

    def bad_handler() -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(bad_handler)
    object.__setattr__(comp, "dep", map_backend({"bad": object()}))
    plan = compile_execution_plan(
        comp,
        injector.registry,
        injector.registry.get_global_version(),
        injector.dependency_graph.get_version(),
    )
    assert plan.dynamic
    assert plan.dynamic[0][0] == "bad"


def test_execution_plan_serialization_includes_plan_id() -> None:
    injector = _build_injector()
    plan = injector.compile_spec(Computation.from_function(handler))
    payload = plan.to_dict()
    assert payload["plan_id"] == plan.plan_id
    assert payload["schema_version"] == 1
    encoded = parse_json_mapping_text(plan.to_json())
    assert encoded["plan_id"] == plan.plan_id


@pytest.mark.property
@pytest.mark.parametrize(
    "backend",
    ["pyrsistent", pytest.param("immutables", marks=pytest.mark.requires_optional("immutables"))],
)
def test_execution_plan_canonicalizes_unordered_backend_inputs(
    backend: str, request: pytest.FixtureRequest
) -> None:
    from hypothesis import given
    from hypothesis import strategies as st

    selection = select_map_backend(backend)
    injector = _build_injector(selection)
    computation = Computation.from_function(dynamic_multi_handler, map_backend_selection=selection)
    inputs = tuple(computation.dep.items())
    baseline = injector.compile_spec(computation)
    expected = baseline.to_dict()
    request.node.user_properties.extend(
        [("map_backend", backend), ("canonical_plan", baseline.to_json())]
    )

    @given(st.permutations(inputs))
    def check(order: list[tuple[str, object]]) -> None:
        object.__setattr__(computation, "dep", map_backend(dict(order), selection=selection))
        actual = compile_execution_plan(
            computation,
            injector.registry,
            injector.registry.get_global_version(),
            injector.dependency_graph.get_version(),
        )
        assert actual.to_dict() == expected
        assert isinstance(actual.plan_id, str)
        assert hash(actual.plan_id) == hash(expected["plan_id"])

    check()
