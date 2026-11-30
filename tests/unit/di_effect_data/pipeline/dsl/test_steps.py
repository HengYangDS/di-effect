"""Tests for pipeline DSL step builders."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step

# ============================================================================
# Tests
# ============================================================================


def test_extract_step_accepts_namespaced_source_keys() -> None:
    step_spec = extract_step(
        name="extract_orders",
        source={
            "source.type": "file",
            "source.path": "/tmp/orders.csv",
            "source.format": "csv",
            "source.params": {"infer_types": True},
            "source.pk": {"orders": "order_id"},
        },
        outputs=("orders",),
    )
    assert step_spec.metadata["source.type"] == "file"
    assert step_spec.metadata["source.path"] == "/tmp/orders.csv"
    assert step_spec.metadata["source.format"] == "csv"
    assert step_spec.metadata["source.params"] == {"infer_types": True}
    assert step_spec.metadata["source.pk"] == {"orders": "order_id"}
    assert step_spec.outputs == ("orders",)


@pytest.mark.parametrize(
    "source",
    [
        {"type": "file"},
        {"path": "/tmp/orders.csv"},
        {"format": "csv"},
        {"params": {"infer_types": True}},
        {"pk": {"orders": "order_id"}},
        {"source.type": "s3", "type": "file"},
    ],
)
def test_extract_step_rejects_unprefixed_source_keys(source: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        extract_step(name="extract_orders", source=source)


def test_load_step_accepts_namespaced_sink_keys() -> None:
    step_spec = load_step(
        name="load_orders",
        sink={
            "sink.type": "duckdb",
            "sink.database": "/data/warehouse.duckdb",
            "sink.table": "orders",
            "sink.mode": "append",
            "sink.params": {"database": "/data/warehouse.duckdb"},
        },
        inputs=("orders",),
    )
    assert step_spec.metadata["sink.type"] == "duckdb"
    assert step_spec.metadata["sink.database"] == "/data/warehouse.duckdb"
    assert step_spec.metadata["sink.table"] == "orders"
    assert step_spec.metadata["sink.mode"] == "append"
    assert step_spec.metadata["sink.params"] == {"database": "/data/warehouse.duckdb"}
    assert step_spec.inputs == ("orders",)


@pytest.mark.parametrize(
    "sink",
    [
        {"type": "duckdb"},
        {"table": "orders"},
        {"database": "/data/warehouse.duckdb"},
        {"params": {"database": "/data/warehouse.duckdb"}},
        {"sink.type": "duckdb", "table": "orders"},
    ],
)
def test_load_step_rejects_unprefixed_sink_keys(sink: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        load_step(name="load_orders", sink=sink, inputs=("orders",))


def test_noop_step_returns_none() -> None:
    from di_effect_data.pipeline.dsl.steps import _noop_step

    assert _noop_step() is None


def test_extract_step_rejects_non_mapping() -> None:
    with pytest.raises(TypeError):
        extract_step(name="bad", source=["nope"])  # type: ignore[arg-type]


def test_load_step_rejects_non_mapping() -> None:
    with pytest.raises(TypeError):
        load_step(name="bad", sink=["nope"])  # type: ignore[arg-type]


def test_extract_step_keeps_unknown_keys() -> None:
    step_spec = extract_step(
        name="extract_misc",
        source={"custom.key": 1},
    )
    assert step_spec.metadata["custom.key"] == 1
