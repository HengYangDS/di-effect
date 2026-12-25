"""Data-platform hot-path pipeline spec source.

Responsibility:
    Own canonical hot-path PipelineSpec builders shared by orchestration projections.
Usage:
    Import from projection tests and examples; this cataloged source is not a narrative runner.
Boundary:
    Spec construction only; runtime execution and generated artifacts stay under root ``build/``.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path
from typing import cast

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._data_map_health import apply_health_template
from examples.data_platform._runtime._data_map_health import write_data_map_snapshot

# ============================================================================
# Types and Constants
# ============================================================================

DOLPHINDB_FALLBACK_DIR = Path("build/runtime/work/examples/hot_path")
DEFAULT_DATA_MAP_PATH = DOLPHINDB_FALLBACK_DIR / "data_map.json"
DATA_MAP_SNAPSHOT_TIME = "2026-01-02T09:30:00"

# ============================================================================
# Public API
# ============================================================================


def build_hot_path_l1_skeleton_spec(*, data_map_path: Path | None = None) -> PipelineSpec:
    """Build the canonical event-driven hot-path L1 pipeline spec."""
    write_target = _resolve_data_map_path(data_map_path)

    @step(
        name="ingest_tick_events",
        outputs=("ds://ods/market/tick_ods",),
        metadata={
            "source.type": "kafka",
            "source.params": {
                "bootstrap_servers": "kafka:9092",
                "topics": ["market_ticks"],
                "max_messages": 10000,
                "timeout_s": 1.0,
                "value.format": "json",
            },
            "checkpoint.store.type": "redis",
            "checkpoint.store.uri": "redis://redis:6379/0",
            "checkpoint.key": "market_ticks:offset",
            "resource.queue": "hot_path",
        },
    )
    def _ingest_tick_events() -> None:
        return None

    @step(
        name="minute_base_v0",
        inputs=("ds://ods/market/tick_ods",),
        outputs=("ds://market/minute_base",),
        metadata={
            "sink.type": "dolphindb",
            "sink.database": "dfs://market_hot",
            "sink.table": "minute_base",
            "sink.mode": "append",
            "sink.path": (DOLPHINDB_FALLBACK_DIR / "minute_base.json").as_posix(),
            "resource.queue": "hot_path",
        },
    )
    def _minute_base_v0() -> None:
        return None

    @step(
        name="minute_patch",
        inputs=("ds://market/minute_base",),
        outputs=("ds://market/minute_patch",),
        metadata={
            "sink.type": "dolphindb",
            "sink.database": "dfs://market_hot",
            "sink.table": "minute_patch",
            "sink.mode": "append",
            "sink.path": (DOLPHINDB_FALLBACK_DIR / "minute_patch.json").as_posix(),
            "resource.queue": "hot_path",
        },
    )
    def _minute_patch() -> None:
        return None

    @step(
        name="hot_sla_monitor",
        inputs=("ds://market/minute_base",),
        outputs=("ds://obs/hot_path_metrics",),
        metadata={
            "resource.queue": "hot_path",
        },
    )
    def _hot_sla_monitor(_minute_base: object = None) -> None:
        # Dagster hands each step the outputs of the steps that it depends on.
        return None

    @step(
        name="hot_health_score",
        inputs=("ds://obs/hot_path_metrics",),
        outputs=("ds://obs/hot_path_health",),
        metadata={
            "resource.queue": "hot_path",
        },
    )
    def _hot_health_score(_metrics: object = None) -> None:
        # Dagster hands each step the outputs of the steps that it depends on.
        return None

    @step(
        name="data_map_snapshot",
        inputs=("ds://obs/hot_path_health",),
        outputs=("ds://catalog/data_map_snapshot",),
        metadata={
            "sink.type": "file",
            "sink.path": DEFAULT_DATA_MAP_PATH.as_posix(),
            "sink.format": "json",
            "resource.queue": "hot_path",
        },
    )
    def _data_map_snapshot() -> None:
        snapshot = build_data_map_snapshot(
            (build_hot_path_l1_skeleton_spec(data_map_path=write_target),),
            snapshot_time=DATA_MAP_SNAPSHOT_TIME,
        )
        apply_health_template(snapshot, "ds://market/minute_rt")
        write_data_map_snapshot(write_target, snapshot)

    return (
        pipeline(
            "hot_path_l1_skeleton",
            metadata={
                "trigger.type": "event",
                "trigger.source": "kafka",
                "trigger.event": "topic://market_ticks",
                "obs.freshness_sla_s": 5,
                "catalog.name": "market_hot_path",
                "catalog.owner": "data-platform",
                "catalog.tier": "gold",
                "ownership.team": "data-platform",
                "dataset.id": "ds://market/minute_base",
                "release.version": "2026.1",
            },
        )
        .steps(
            _step_callable(_ingest_tick_events),
            _step_callable(_minute_base_v0),
            _step_callable(_minute_patch),
            _step_callable(_hot_sla_monitor),
            _step_callable(_hot_health_score),
            _step_callable(_data_map_snapshot),
        )
        .build()
    )


def build_hot_path_reconcile_spec(*, data_map_path: Path | None = None) -> PipelineSpec:
    """Build the canonical nightly hot-path reconcile pipeline spec."""
    write_target = _resolve_data_map_path(data_map_path)

    @step(
        name="reconcile_minute_patch",
        inputs=("ds://market/minute_base", "ds://market/minute_patch"),
        outputs=("ds://market/minute_rt",),
        metadata={
            "source.type": "dolphindb",
            "source.table": "minute_base",
            DDB_DATABASE: "dfs://market_hot",
            RESOURCE_URI: "res://di-effect/examples/ddb/examples/market/reconcile-minute-patch@v1",
            RESOURCE_TYPE: "ddb",
            DDB_TARGET_TABLE: "minute_rt",
            "sink.type": "dolphindb",
            "sink.database": "dfs://market_hot",
            "sink.table": "minute_rt",
            "sink.mode": "append",
            "resource.queue": "cold_path",
        },
    )
    def _reconcile_minute_patch() -> None:
        return None

    @step(
        name="pit_finalize",
        inputs=("ds://market/minute_rt",),
        outputs=("ds://market/minute_pit",),
        metadata={
            "sink.type": "dolphindb",
            "sink.database": "dfs://market_hot",
            "sink.table": "minute_pit",
            "sink.mode": "append",
            "sink.path": (DOLPHINDB_FALLBACK_DIR / "minute_pit.json").as_posix(),
            "resource.queue": "cold_path",
        },
    )
    def _pit_finalize() -> None:
        return None

    @step(
        name="data_map_snapshot",
        inputs=("ds://market/minute_pit",),
        outputs=("ds://catalog/data_map_snapshot",),
        metadata={
            "sink.type": "file",
            "sink.path": DEFAULT_DATA_MAP_PATH.as_posix(),
            "sink.format": "json",
            "resource.queue": "cold_path",
        },
    )
    def _data_map_snapshot() -> None:
        snapshot = build_data_map_snapshot(
            (build_hot_path_reconcile_spec(data_map_path=write_target),),
            snapshot_time=DATA_MAP_SNAPSHOT_TIME,
        )
        apply_health_template(snapshot, "ds://market/minute_rt")
        write_data_map_snapshot(write_target, snapshot)

    return (
        pipeline(
            "hot_path_reconcile",
            metadata={
                "catalog.name": "market_hot_path_reconcile",
                "catalog.owner": "data-platform",
                "catalog.tier": "gold",
                "dataset.id": "ds://market/minute_pit",
                "ownership.team": "data-platform",
                "backfill.window": "1d",
                "lifecycle.retention_days": 365,
                "quality.profile": "standard",
                "release.version": "2026.1",
            },
        )
        .schedule("0 3 * * *")
        .steps(
            _step_callable(_reconcile_minute_patch),
            _step_callable(_pit_finalize),
            _step_callable(_data_map_snapshot),
        )
        .build()
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_data_map_path(path: Path | None) -> Path:
    """Resolve the concrete data-map write target."""
    return path if path is not None else DEFAULT_DATA_MAP_PATH


def _step_callable(value: object) -> Callable[..., object]:
    """Return a decorator-produced step as a callable for static analyzers."""
    return cast("Callable[..., object]", value)
