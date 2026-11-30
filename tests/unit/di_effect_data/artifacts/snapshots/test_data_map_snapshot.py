"""Tests for data map snapshot helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.artifacts.snapshots.data_map import compute_data_map_impact
from di_effect_data.artifacts.snapshots.data_map import compute_data_map_upstream
from di_effect_data.artifacts.snapshots.data_map import diff_data_map_snapshots
from di_effect_data.artifacts.snapshots.data_map import filter_data_map_snapshot
from di_effect_data.artifacts.snapshots.data_map import index_data_map_snapshot
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_data.ir.storage.cas import cas_hash
from di_effect_data.ir.translation.pipeline import build_pipeline_ir
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Private Helpers
# ============================================================================


@step(
    name="transform",
    inputs=("ds://raw/orders",),
    outputs=("ds://curated/orders",),
    metadata={"schema.name": "orders", "schema.version": "1"},
)
def transform_orders(data: object) -> object:
    return data


@step(
    name="enrich",
    inputs=("ds://curated/orders",),
    outputs=("ds://feature/orders",),
    metadata={"schema.name": "features", "schema.version": "2"},
)
def enrich_orders(data: object) -> object:
    return data


@step(
    name="source_only",
    inputs=(),
    outputs=("ds://raw/only",),
)
def source_only() -> None:
    return None


@step(
    name="sink_only",
    inputs=("ds://raw/only",),
    outputs=(),
)
def sink_only(data: object) -> object:
    return data


# ============================================================================
# Tests
# ============================================================================


def test_build_data_map_snapshot() -> None:
    spec = (
        pipeline(
            "orders_pipeline",
            metadata={
                "catalog.owner": "team-data",
                "catalog.tier": "gold",
                "governance.classification": "pii",
                "governance.region": "cn-hk",
                "release.version": "1.0.0",
            },
        )
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")
    assert snapshot["release_version"] == "1.0.0"
    assert len(snapshot["lineage"]) == 1
    datasets = {item["id"]: item for item in snapshot["datasets"]}
    assert "ds://raw/orders" in datasets
    assert "ds://curated/orders" in datasets
    assert datasets["ds://curated/orders"]["schema"]["name"] == "orders"
    assert datasets["ds://curated/orders"]["schema"]["version"] == "1"
    assert datasets["ds://raw/orders"]["outputs"] == ["ds://curated/orders"]
    assert datasets["ds://raw/orders"]["region"] == "cn-hk"


def test_build_data_map_snapshot_takes_ir_hash_from_the_stored_payload() -> None:
    spec = (
        pipeline("orders_pipeline", metadata={"pipeline.ir.hash": "forged"})
        .steps(transform_orders)
        .build()
    )

    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")

    edge = snapshot["lineage"][0]
    assert edge["pipeline_ir_hash"] == cas_hash(build_pipeline_ir(spec))
    assert "query_ir_logical_hash" not in edge


def test_build_data_map_snapshot_hashes_equal_the_emitted_envelope(tmp_path: Path) -> None:
    sql_path = tmp_path / "query.sql"
    sql_path.write_text("select 1", encoding="utf-8")

    @step(
        name="query",
        inputs=("ds://raw/orders",),
        outputs=("ds://curated/orders",),
        metadata={RESOURCE_TYPE: "sql", RESOURCE_URI: str(sql_path)},
    )
    def query_orders(data: object) -> object:
        return data

    spec = pipeline("sql_pipeline").steps(query_orders).build()

    edge = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")["lineage"][0]
    envelope = emit_pipeline_ir(spec, cas_root=str(tmp_path / "cas"))["envelope"]

    assert edge["pipeline_ir_hash"] == envelope["pipeline.ir.hash"]
    assert edge["query_ir_logical_hash"] == envelope["query.ir.logical.hash"]


def test_build_data_map_snapshot_defaults_and_skips_missing_io() -> None:
    spec = pipeline("noop_pipeline").steps(source_only, sink_only).build()
    snapshot = build_data_map_snapshot(spec)
    assert snapshot["snapshot_time"]
    assert snapshot["lineage"] == []


def test_build_data_map_snapshot_explicit_release_version() -> None:
    spec = pipeline("orders_pipeline").steps(transform_orders).build()
    snapshot = build_data_map_snapshot(
        spec, snapshot_time="2026-01-01T00:00:00", release_version="2.0.0"
    )
    assert snapshot["release_version"] == "2.0.0"


def test_build_data_map_snapshot_release_version_none() -> None:
    spec = (
        pipeline("orders_pipeline", metadata={"release.version": None})
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")
    assert "release_version" not in snapshot


def test_build_data_map_snapshot_overrides_and_multi_specs() -> None:
    spec_a = (
        pipeline("pipeline_a", metadata={"release.version": "1.0.0"})
        .steps(transform_orders)
        .build()
    )
    spec_b = (
        pipeline("pipeline_b", metadata={"release.version": "2.0.0"}).steps(enrich_orders).build()
    )
    snapshot = build_data_map_snapshot(
        (spec_a, spec_b),
        dataset_overrides={
            "ds://raw/orders": {
                "owner": "override-team",
                "tier": "silver",
                "classification": "internal",
                "schema": {"name": "raw-orders", "version": "v1"},
            }
        },
        snapshot_time="2026-01-01T00:00:00",
    )
    assert "release_version" not in snapshot
    datasets = {item["id"]: item for item in snapshot["datasets"]}
    overridden = datasets["ds://raw/orders"]
    assert overridden["owner"] == "override-team"
    assert overridden["tier"] == "silver"
    assert overridden["classification"] == "internal"
    assert overridden["schema"]["name"] == "raw-orders"
    assert datasets["ds://raw/orders"]["outputs"] == ["ds://curated/orders"]
    assert datasets["ds://curated/orders"]["inputs"] == ["ds://raw/orders"]
    assert datasets["ds://curated/orders"]["outputs"] == ["ds://feature/orders"]
    assert datasets["ds://feature/orders"]["inputs"] == ["ds://curated/orders"]


def test_build_data_map_snapshot_is_topology_stable() -> None:
    @step(
        name="publish",
        inputs=("ds://stage/orders",),
        outputs=("ds://mart/orders",),
        metadata={"schema.name": "mart_orders", "schema.version": "2"},
    )
    def publish(data: object) -> object:
        return data

    @step(
        name="stage",
        inputs=("ds://raw/orders",),
        outputs=("ds://stage/orders",),
        metadata={"schema.name": "stage_orders", "schema.version": "1"},
    )
    def stage(data: object) -> object:
        return data

    spec = pipeline("stable_pipeline").steps(publish, stage).build()

    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")
    ir_hash = cas_hash(build_pipeline_ir(spec))

    assert snapshot["lineage"] == [
        {
            "from": "ds://raw/orders",
            "to": "ds://stage/orders",
            "pipeline": "stable_pipeline",
            "step": "stage",
            "pipeline_ir_hash": ir_hash,
        },
        {
            "from": "ds://stage/orders",
            "to": "ds://mart/orders",
            "pipeline": "stable_pipeline",
            "step": "publish",
            "pipeline_ir_hash": ir_hash,
        },
    ]


def test_filter_data_map_snapshot() -> None:
    spec = (
        pipeline(
            "orders_pipeline",
            metadata={
                "catalog.owner": "team-data",
                "catalog.tier": "gold",
                "governance.classification": "pii",
                "governance.region": "cn-hk",
            },
        )
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")
    filtered = filter_data_map_snapshot(snapshot, owner="team-data", tier="gold")
    assert len(filtered) == 2
    filtered = filter_data_map_snapshot(snapshot, classification="pii")
    assert len(filtered) == 2
    filtered = filter_data_map_snapshot(snapshot, region="cn-hk")
    assert len(filtered) == 2
    filtered = filter_data_map_snapshot(snapshot, owner="other")
    assert filtered == ()

    filtered = filter_data_map_snapshot(snapshot, tier="silver")
    assert filtered == ()
    filtered = filter_data_map_snapshot(snapshot, region="us")
    assert filtered == ()
    filtered = filter_data_map_snapshot(snapshot, classification="confidential")
    assert filtered == ()


def test_filter_data_map_snapshot_text_query() -> None:
    spec = pipeline("orders_pipeline").steps(transform_orders).build()
    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")
    filtered = filter_data_map_snapshot(snapshot, text="raw")
    assert any(item["id"] == "ds://raw/orders" for item in filtered)


def test_filter_data_map_snapshot_skips_invalid_items() -> None:
    snapshot = {
        "datasets": [
            "bad",
            {"id": "ds://ok", "owner": "team", "tier": "gold", "classification": "pii"},
        ],
    }
    filtered = filter_data_map_snapshot(snapshot, owner="team")
    assert len(filtered) == 1
    assert filtered[0]["id"] == "ds://ok"


def test_index_data_map_snapshot() -> None:
    spec = (
        pipeline(
            "orders_pipeline",
            metadata={
                "catalog.owner": "team-data",
                "catalog.tier": "gold",
            },
        )
        .steps(transform_orders)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time="2026-01-01T00:00:00")
    index = index_data_map_snapshot(snapshot)
    assert "ds://raw/orders" in index
    assert "ds://curated/orders" in index


def test_index_data_map_snapshot_invalid_payload() -> None:
    assert index_data_map_snapshot({"datasets": "bad"}) == {}
    assert index_data_map_snapshot({"datasets": [1, {"id": None}]}) == {}
    assert index_data_map_snapshot({"datasets": None}) == {}


def test_build_data_map_snapshot_requires_specs() -> None:
    with pytest.raises(ValueError):
        build_data_map_snapshot((), snapshot_time="2026-01-01T00:00:00")


def test_filter_data_map_snapshot_invalid_payload() -> None:
    assert filter_data_map_snapshot({"datasets": None}) == ()


def test_diff_data_map_snapshots_detects_changes() -> None:
    previous = {
        "datasets": [
            {
                "id": "ds://raw",
                "owner": "team-a",
                "tier": "silver",
                "schema": {"name": "raw", "version": "1"},
                "classification": "internal",
            },
            {
                "id": "ds://curated",
                "owner": "team-a",
                "tier": "gold",
                "schema": {"name": "curated", "version": "1"},
                "classification": "internal",
            },
        ],
        "lineage": [{"from": "ds://raw", "to": "ds://curated"}],
    }
    current = {
        "datasets": [
            {
                "id": "ds://raw",
                "owner": "team-b",
                "tier": "gold",
                "schema": {"name": "raw", "version": "2"},
                "classification": "pii",
            },
            {
                "id": "ds://feature",
                "owner": "team-b",
                "tier": "gold",
                "schema": {"name": "feature", "version": "1"},
                "classification": "pii",
            },
        ],
        "lineage": [{"from": "ds://raw", "to": "ds://feature"}],
    }

    diff = diff_data_map_snapshots(previous, current)

    assert diff["datasets.added"] == ["ds://feature"]
    assert diff["datasets.removed"] == ["ds://curated"]
    assert diff["schema.changed"][0]["id"] == "ds://raw"
    assert diff["owner.changed"][0]["before"] == "team-a"
    assert diff["tier.changed"][0]["after"] == "gold"
    assert diff["classification.changed"][0]["after"] == "pii"
    assert diff["lineage.added"][0]["to"] == "ds://feature"
    assert diff["lineage.removed"][0]["to"] == "ds://curated"


def test_compute_data_map_impact_and_upstream() -> None:
    snapshot = {
        "datasets": [
            {"id": "a"},
            {"id": "b"},
            {"id": "c"},
            {"id": "d"},
        ],
        "lineage": [
            {"from": "a", "to": "b"},
            {"from": "b", "to": "c"},
            {"from": "a", "to": "d"},
        ],
    }

    assert compute_data_map_impact(snapshot, "a") == ("b", "c", "d")
    assert compute_data_map_upstream(snapshot, "c") == ("a", "b")


def test_compute_data_map_impact_with_overlap() -> None:
    snapshot = {
        "datasets": [{"id": "a"}, {"id": "b"}, {"id": "c"}],
        "lineage": [
            {"from": "a", "to": "b"},
            {"from": "a", "to": "c"},
            {"from": "c", "to": "b"},
        ],
    }

    assert compute_data_map_impact(snapshot, "a") == ("b", "c")


def test_compute_data_map_lineage_without_dataset_registry() -> None:
    snapshot = {
        "datasets": [],
        "lineage": [
            {"from": "raw", "to": "stage"},
            {"from": "stage", "to": "mart"},
        ],
    }

    assert compute_data_map_impact(snapshot, "raw") == ("mart", "stage")
    assert compute_data_map_upstream(snapshot, "mart") == ("raw", "stage")


def test_diff_data_map_snapshots_ignores_invalid_entries() -> None:
    previous = {
        "datasets": [{"id": "a"}, {"id": None}, "bad"],
        "lineage": [{"from": "a", "to": "b"}, {"from": None, "to": "c"}, "bad"],
    }
    current = {
        "datasets": [{"id": "a"}, {"id": "b"}],
        "lineage": [{"from": "a", "to": "b"}],
    }

    diff = diff_data_map_snapshots(previous, current)

    assert diff["datasets.added"] == ["b"]
    assert diff["datasets.removed"] == []
