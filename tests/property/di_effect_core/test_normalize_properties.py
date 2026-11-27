"""Property-based checks for core normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.property

# ============================================================================
# Tests
# ============================================================================


def test_normalize_non_empty_str_idempotent() -> None:
    from hypothesis import assume
    from hypothesis import given
    from hypothesis import strategies as st

    from di_effect_core.normalize.strings import normalize_non_empty_str

    @given(st.text(min_size=1))
    def _check(value: str) -> None:
        assume(value.strip() != "")
        first = normalize_non_empty_str(value, field="value")
        second = normalize_non_empty_str(first, field="value")
        assert first == second

    _check()


def test_normalize_optional_str_returns_none_for_blanks() -> None:
    from hypothesis import given
    from hypothesis import strategies as st

    from di_effect_core.normalize.strings import normalize_optional_str

    @given(st.text(min_size=0, max_size=10))
    def _check(value: str) -> None:
        if value.strip() == "":
            assert normalize_optional_str(value, field="value") is None

    _check()


def test_normalize_choice_lowercase_invariants() -> None:
    from hypothesis import assume
    from hypothesis import given
    from hypothesis import strategies as st

    from di_effect_core.normalize.sequence import normalize_choice

    allowed = ["alpha", "beta", "gamma"]

    @given(st.sampled_from(["ALPHA", "beta", " Gamma "]))
    def _check(value: str) -> None:
        assume(value.strip() != "")
        normalized = normalize_choice(value, field="value", allowed=allowed, lower=True)
        assert normalized in allowed

    _check()
