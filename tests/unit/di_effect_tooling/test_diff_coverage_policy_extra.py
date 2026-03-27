"""Extra coverage tests for di_effect_tooling.repo.diff_coverage_policy."""

import pytest

from di_effect_tooling.repo.diff_coverage_policy import _as_bool
from di_effect_tooling.repo.diff_coverage_policy import _as_float
from di_effect_tooling.repo.diff_coverage_policy import _as_prefix_tuple
from di_effect_tooling.repo.diff_coverage_policy import _as_string


class TestAsString:
    def test_valid(self) -> None:
        assert _as_string('  hello  ') == 'hello'

    def test_non_string_raises(self) -> None:
        with pytest.raises(TypeError, match='Expected str'):
            _as_string(42)


class TestAsFloat:
    def test_int(self) -> None:
        assert _as_float(5) == 5.0

    def test_float(self) -> None:
        assert _as_float(3.14) == 3.14

    def test_str(self) -> None:
        assert _as_float('  2.5 ') == 2.5

    def test_invalid_raises(self) -> None:
        with pytest.raises(TypeError, match='Expected float-like'):
            _as_float([1])


class TestAsBool:
    def test_true(self) -> None:
        assert _as_bool(True) is True

    def test_false(self) -> None:
        assert _as_bool(False) is False

    def test_non_bool_raises(self) -> None:
        with pytest.raises(TypeError, match='Expected bool'):
            _as_bool(1)


class TestAsPrefixTuple:
    def test_valid(self) -> None:
        result = _as_prefix_tuple(['docs/', 'tests'])
        assert result == ('docs/', 'tests/')

    def test_non_list_raises(self) -> None:
        with pytest.raises(TypeError, match='Expected list'):
            _as_prefix_tuple('not a list')

    def test_non_str_item_raises(self) -> None:
        with pytest.raises(TypeError, match='Expected list\\[str\\]'):
            _as_prefix_tuple(['ok', 42])

    def test_empty_items_filtered(self) -> None:
        result = _as_prefix_tuple(['docs/', '', '  '])
        assert result == ('docs/',)
