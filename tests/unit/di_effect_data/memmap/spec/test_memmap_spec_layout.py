"""Tests for memmap layout formatting helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.memmap.spec.layout import format_memmap_shape

# ============================================================================
# Tests
# ============================================================================


def test_format_memmap_shape() -> None:
    assert format_memmap_shape((2, 3)) == '2,3'
    assert format_memmap_shape([4, 5, 6]) == '4,5,6'
    with pytest.raises(TypeError):
        format_memmap_shape('2,3')  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        format_memmap_shape([])
    with pytest.raises(ValueError):
        format_memmap_shape([0, 1])
