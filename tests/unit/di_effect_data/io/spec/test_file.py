"""Tests for filesystem IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.file import file_source

# ============================================================================
# Tests
# ============================================================================


def test_file_source_normalizes_format_and_params() -> None:
    metadata = file_source(
        path="/tmp/orders.csv",
        fmt="CSV",
        params={"infer_types": True},
    )
    assert metadata == {
        "source.type": "file",
        "source.path": "/tmp/orders.csv",
        "source.format": "csv",
        "source.params": {"infer_types": True},
    }


def test_file_sink_omits_params_when_empty() -> None:
    metadata = file_sink(path="/tmp/orders_out.csv", fmt="csv")
    assert metadata == {
        "sink.type": "file",
        "sink.path": "/tmp/orders_out.csv",
        "sink.format": "csv",
    }
