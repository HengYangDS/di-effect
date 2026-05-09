"""Tests for memmap file-spec validation."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.memmap.spec.artifacts.file import MemmapSpec

# ============================================================================
# Tests
# ============================================================================


def test_memmap_spec_validation_errors() -> None:
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=())
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(-1,))
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(1,), mode='bad')
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(1,), order='Z')
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(1,), offset=-1)
