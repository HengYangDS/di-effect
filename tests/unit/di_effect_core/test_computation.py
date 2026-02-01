"""Tests for Computation."""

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

