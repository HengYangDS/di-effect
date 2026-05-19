"""Tests for Computation."""

# ============================================================================
# Imports
# ============================================================================

import warnings

import pytest

import di_effect_foundation.runtime.attrs as attrs
from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.markers.values import ConfigKey
from di_effect_core.markers.values import Value
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.runtime.lazy import Lazy
from di_effect_foundation.runtime.map_backend import map_backend

# ============================================================================
# Private Helpers
# ============================================================================


class Repo:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_computation_dep_extraction() -> None:
    def handler(repo: Inject[Repo], limit: Param[int]) -> str:
        return 'ok'

    comp = Computation.from_function(handler)
    dep = comp.dep
    assert dep.get('repo') is Repo
    assert dep.get('limit') is None


def test_computation_wraps_non_result() -> None:
    def handler() -> int:
        return 3

    comp = Computation.from_function(handler)
    try:
        comp.effect.run({})
    except ContractError:
        pass
    else:
        raise AssertionError('Expected ContractError')


def test_computation_dep_filters_untyped_and_variadic() -> None:
    class Dep:
        pass

    def handler(
        self: object,
        dep: Inject[Dep],
        count: Param[int],
        missing: object,
        *args: object,
        **kwargs: object,
    ) -> str:
        _ = (self, args, kwargs)
        return 'ok'

    del handler.__annotations__['missing']
    comp = Computation.from_function(handler, strict=False)
    dep_map = comp.dep
    assert dep_map.to_dict() == {'dep': Dep}


def test_computation_map_handles_result_and_value() -> None:
    def handler(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    comp = Computation.from_function(handler)
    mapped = comp.map(lambda value: value * 2)
    result = mapped.effect.run({'value': 2})
    assert result.unwrap() == 6

    def handler_plain(value: int) -> int:
        return value + 1

    comp_plain = Computation.from_pure(handler_plain)
    mapped_plain = comp_plain.map(lambda value: value * 2)
    result_plain = mapped_plain.effect.run({'value': 2})
    assert result_plain.unwrap() == 6


def test_computation_map_preserves_metadata_policies_and_hooks() -> None:
    def handler(value: int) -> int:
        return value + 1

    comp = Computation.from_pure(handler)
    metadata = map_backend({'team': 'core'})
    comp = attrs.evolve(comp, metadata=metadata, policies=('policy',), hooks=('hook',))
    mapped = comp.map(lambda value: value * 2)

    assert mapped.metadata.to_dict() == comp.metadata.to_dict()
    assert mapped.policies == comp.policies
    assert mapped.hooks == comp.hooks


def test_computation_defaults_map_backend_selection_when_none() -> None:
    def handler() -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation(
        fn=handler,
        effect=Effect(lambda _ctx: Result.success(1)),
        map_backend_selection=None,
    )

    assert comp.map_backend_selection.info['mode'] == 'auto'


def test_computation_validate_dependencies_reports_issues() -> None:
    class Dep:
        pass

    def handler(dep: Inject[Dep], count: Inject[int], missing: object) -> str:
        _ = missing
        return 'ok'

    del handler.__annotations__['missing']
    report = Computation.from_function(handler, strict=False).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert report.ok is False
    assert 'DI-COMP-DEP-001' in codes
    assert 'DI-COMP-DEP-004' in codes


def test_computation_validate_dependencies_passes_for_injected_types() -> None:
    class Dep:
        pass

    def handler(dep: Inject[Dep]) -> str:
        return 'ok'

    report = Computation.from_function(handler).validate_dependencies()
    assert report.ok


def test_computation_validate_dependencies_warns_on_unmarked_params() -> None:
    def handler(value: int) -> str:
        return str(value)

    report = Computation.from_function(handler, strict=False).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert 'DI-COMP-DEP-002' in codes


def test_computation_dep_uses_value_marker() -> None:
    def handler(limit: Value[int]) -> Result[Exception, int]:
        return Result.success(limit)

    dep = Computation.from_function(handler).dep
    assert 'limit' in dep


def test_computation_warn_markers_and_coverage() -> None:
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(1)

    with pytest.warns(RuntimeWarning):
        comp = Computation.from_function(handler, strict='warn')

    coverage = comp.marker_coverage()
    assert coverage['total'] == 1
    assert coverage['marked'] == 0
    assert coverage['unmarked'] == 1


def test_computation_warn_markers_ok_returns_report() -> None:
    def handler(dep: Inject[Repo]) -> Result[Exception, Repo]:
        return Result.success(dep)

    with warnings.catch_warnings(record=True) as records:
        report = Computation.from_function(handler, strict=False).warn_markers()
    assert report.ok is True
    assert records == []


def test_computation_warn_markers_debug_payload() -> None:
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(1)

    with pytest.warns(RuntimeWarning) as info:
        Computation.from_function(handler, strict=False).warn_markers(
            diagnostics_level='debug',
            diagnostics={'extra': 'detail'},
        )

    message = str(info[0].message)
    assert 'Marker coverage' in message
    assert 'Diagnostics' in message


def test_computation_warn_markers_debug_without_diagnostics() -> None:
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(1)

    with pytest.warns(RuntimeWarning) as info:
        Computation.from_function(handler, strict=False).warn_markers(
            diagnostics_level='debug',
        )

    message = str(info[0].message)
    assert 'Marker coverage' in message
    assert 'Diagnostics' not in message


def test_computation_require_markers_raises_contract_error() -> None:
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(value)

    comp = Computation.from_function(handler, strict=False)
    with pytest.raises(ContractError):
        comp.require_markers()


def test_computation_require_markers_debug_without_diagnostics() -> None:
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(value)

    comp = Computation.from_function(handler, strict=False)
    with pytest.raises(ContractError) as excinfo:
        comp.require_markers(diagnostics_level='debug')
    diagnostics = excinfo.value.context.get('diagnostics')
    assert diagnostics is not None
    assert 'extra' not in diagnostics


def test_computation_require_markers_debug_diagnostics() -> None:
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(value)

    comp = Computation.from_function(handler, strict=False)
    with pytest.raises(ContractError) as excinfo:
        comp.require_markers(
            diagnostics_level='debug',
            diagnostics={'extra': 'detail'},
        )
    diagnostics = excinfo.value.context.get('diagnostics')
    assert diagnostics is not None
    assert diagnostics['extra'] == 'detail'
    assert 'Fix:' in excinfo.value.message


def test_computation_validate_dependencies_inject_without_target() -> None:
    def handler(dep: Inject) -> str:  # type: ignore[valid-type]
        return 'ok'

    report = Computation.from_function(handler, strict=False).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert 'DI-COMP-DEP-003' in codes


def test_computation_validate_dependencies_skips_self_and_variadic() -> None:
    def handler(self: object, dep: Inject[Repo], *args: object, **kwargs: object) -> str:
        _ = (self, args, kwargs)
        return 'ok'

    report = Computation.from_function(handler, strict=False).validate_dependencies()
    assert report.ok is True


def test_computation_dep_skips_inject_without_target() -> None:
    def handler(dep: Inject) -> Result[Exception, int]:  # type: ignore[valid-type]
        return Result.success(1)

    comp = Computation.from_function(handler, strict=False)
    assert 'dep' not in comp.dep.to_dict()


def test_computation_validate_dependencies_lazy_with_param_and_value() -> None:
    def handler(limit: Lazy[Param[int]], cfg: Lazy[ConfigKey[int]]) -> str:
        return 'ok'

    report = Computation.from_function(handler, strict=False).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert 'DI-COMP-DEP-005' in codes


def test_computation_marker_coverage_skips_self_and_variadic() -> None:
    class Service:
        def handler(
            self: 'Service',
            value: object,
            dep: Inject[Repo],
            *args: object,
            **kwargs: object,
        ) -> str:
            _ = (args, kwargs)
            return str(value)

    del Service.handler.__annotations__['value']
    coverage = Computation.from_function(Service.handler, strict=False).marker_coverage()
    assert coverage['total'] == 2
    assert coverage['missing'] == 1
    assert coverage['marked'] == 1
