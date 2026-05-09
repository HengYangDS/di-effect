"""Extra coverage tests for di_effect_tooling.repo.policy.checks.quality.diff_coverage."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.repo.policy.checks.quality.diff_coverage import _as_prefix_tuple
from di_effect_tooling.repo.policy.checks.quality.diff_coverage import _as_string

# ============================================================================
# Tests
# ============================================================================


class TestAsString:
    def test_valid(self) -> None:
        assert _as_string('  hello  ') == 'hello'

    def test_non_string_raises(self) -> None:
        with pytest.raises(TypeError, match='Expected str'):
            _as_string(42)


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
