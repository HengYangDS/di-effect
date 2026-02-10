"""Tests for Computation."""

import di_effect_compat.patches as attrs
from di_effect_compat.map_backend import map_backend
from di_effect_core.computation import Computation
from di_effect_core.result.core import Result


class Repo:
    pass


def test_computation_dep_extraction():
    def handler(repo: Repo, limit: int) -> str:
        return 'ok'

    comp = Computation.from_function(handler)
    dep = comp.dep
    assert dep.get('repo') is Repo
    assert dep.get('limit') is None


def test_computation_wraps_non_result():
    def handler() -> int:
        return 3

    comp = Computation.from_function(handler)
    result = comp.effect.run({})
    assert isinstance(result, Result)
    assert result.unwrap() == 3


def test_computation_dep_filters_untyped_and_variadic():
    class Dep:
        pass

    def handler(self, dep: Dep, count: int, missing, *args, **kwargs) -> str:
        _ = (self, args, kwargs)
        return 'ok'

    comp = Computation.from_function(handler)
    dep_map = comp.dep
    assert dep_map.to_dict() == {'dep': Dep}


def test_computation_map_handles_result_and_value():
    def handler(value: int) -> Result[Exception, int]:
        return Result.success(value + 1)

    comp = Computation.from_function(handler)
    mapped = comp.map(lambda value: value * 2)
    result = mapped.effect.run({'value': 2})
    assert result.unwrap() == 6

    def handler_plain(value: int) -> int:
        return value + 1

    comp_plain = Computation.from_function(handler_plain)
    mapped_plain = comp_plain.map(lambda value: value * 2)
    result_plain = mapped_plain.effect.run({'value': 2})
    assert result_plain.unwrap() == 6


def test_computation_map_preserves_metadata_policies_and_hooks():
    def handler(value: int) -> int:
        return value + 1

    comp = Computation.from_function(handler)
    metadata = map_backend({'team': 'core'})
    comp = attrs.evolve(comp, metadata=metadata, policies=('policy',), hooks=('hook',))
    mapped = comp.map(lambda value: value * 2)

    assert mapped.metadata.to_dict() == comp.metadata.to_dict()
    assert mapped.policies == comp.policies
    assert mapped.hooks == comp.hooks


def test_computation_validate_dependencies_reports_issues():
    class Dep:
        pass

    def handler(dep: Dep, count: int, missing) -> str:
        _ = missing
        return 'ok'

    report = Computation.from_function(handler).validate_dependencies()
    codes = {issue.code for issue in report.issues}
    assert report.ok is False
    assert 'DI-COMP-DEP-001' in codes
    assert 'DI-COMP-DEP-002' in codes


def test_computation_validate_dependencies_passes_for_injected_types():
    class Dep:
        pass

    def handler(dep: Dep) -> str:
        return 'ok'

    report = Computation.from_function(handler).validate_dependencies()
    assert report.ok
