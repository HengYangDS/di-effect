"""Tests for Computation."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_compat import attrs
from di_effect_compat.map_backend import map_backend
from di_effect_core.computation import Computation
from di_effect_core.exceptions import ContractError
from di_effect_core.markers import Inject
from di_effect_core.markers import Param
from di_effect_core.markers import Value
from di_effect_core.result.core import Result

# ============================================================================
# Helpers
# ============================================================================


class Repo:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_computation_dep_extraction():
    def handler(repo: Inject[Repo], limit: Param[int]) -> str:
        return 'ok'

    comp = Computation.from_function(handler)
    dep = comp.dep
    assert dep.get('repo') is Repo
    assert dep.get('limit') is None


def test_computation_wraps_non_result():
    def handler() -> int:
        return 3

    comp = Computation.from_function(handler)
    try:
        comp.effect.run({})
    except ContractError:
        pass
    else:
        raise AssertionError('Expected ContractError')


def test_computation_dep_filters_untyped_and_variadic():
    class Dep:
        pass

    def handler(self, dep: Inject[Dep], count: Param[int], missing, *args, **kwargs) -> str:
        _ = (self, args, kwargs)
        return 'ok'

    comp = Computation.from_function(handler, strict=False)
    dep_map = comp.dep
    assert dep_map.to_dict() == {'dep': Dep}


def test_computation_map_handles_result_and_value():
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


def test_computation_map_preserves_metadata_policies_and_hooks():
    def handler(value: int) -> int:
        return value + 1

    comp = Computation.from_pure(handler)
    metadata = map_backend({'team': 'core'})
    comp = attrs.evolve(comp, metadata=metadata, policies=('policy',), hooks=('hook',))
    mapped = comp.map(lambda value: value * 2)

    assert mapped.metadata.to_dict() == comp.metadata.to_dict()
    assert mapped.policies == comp.policies
    assert mapped.hooks == comp.hooks


def test_computation_validate_dependencies_reports_issues():
    class Dep:
        pass

    def handler(dep: Inject[Dep], count: Inject[int], missing) -> str:
        _ = missing
        return 'ok'

    report = Computation.from_function(handler, strict=False).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert report.ok is False
    assert 'DI-COMP-DEP-001' in codes
    assert 'DI-COMP-DEP-004' in codes


def test_computation_validate_dependencies_passes_for_injected_types():
    class Dep:
        pass

    def handler(dep: Inject[Dep]) -> str:
        return 'ok'

    report = Computation.from_function(handler).validate_dependencies()
    assert report.ok


def test_computation_validate_dependencies_warns_on_unmarked_params():
    def handler(value: int) -> str:
        return str(value)

    report = Computation.from_function(handler, strict=False).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert 'DI-COMP-DEP-002' in codes


def test_computation_dep_uses_value_marker():
    def handler(limit: Value[int]) -> Result[Exception, int]:
        return Result.success(limit)

    dep = Computation.from_function(handler).dep
    assert 'limit' in dep


def test_computation_warn_markers_and_coverage():
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(1)

    with pytest.warns(RuntimeWarning):
        comp = Computation.from_function(handler, strict='warn')

    coverage = comp.marker_coverage()
    assert coverage['total'] == 1
    assert coverage['marked'] == 0
    assert coverage['unmarked'] == 1
