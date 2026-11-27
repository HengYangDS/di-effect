"""Tests for memmap DSL step builders."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.memmap.steps import memmap_source_step

# ============================================================================
# Tests
# ============================================================================


def test_memmap_steps_with_extra_metadata() -> None:
    source = memmap_source_step(
        name="source",
        path="/tmp/source.dat",
        dtype="float32",
        shape=(2, 2),
        metadata={"x": 1},
    )
    assert source.metadata["x"] == 1

    sink = memmap_sink_step(
        name="sink",
        path="/tmp/sink.dat",
        dtype="float32",
        shape=(2, 2),
        metadata={"y": 2},
    )
    assert sink.metadata["y"] == 2
