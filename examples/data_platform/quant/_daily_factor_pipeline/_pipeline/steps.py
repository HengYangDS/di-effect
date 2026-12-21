"""Step builders for the quant daily factor pipeline."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_data.cdc.events.normalize import normalize_cdc_events
from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.checkpoint import build_watermark
from di_effect_data.cdc.state.zipper import apply_cdc_events
from di_effect_data.checkpoints.stores.file import FileCheckpointStore
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.runtime.context import RunContext
from examples.data_platform._runtime._run_context import as_of_ts_from_context
from examples.data_platform.quant._daily_factor_pipeline.artifacts.snapshot import _build_cdc_events
from examples.data_platform.quant._daily_factor_pipeline.artifacts.zipper import _expand_zipper_rows
from examples.data_platform.quant._daily_factor_pipeline.artifacts.zipper import _load_zipper_state
from examples.data_platform.quant._daily_factor_pipeline.artifacts.zipper import _save_zipper_state
from examples.data_platform.quant._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.data_platform.quant._daily_factor_pipeline.constants import TABLE_NAME
from examples.data_platform.quant._daily_factor_pipeline.factors import _compute_factors
from examples.data_platform.quant._daily_factor_pipeline.factors import _quality_factor_report
from examples.data_platform.quant._daily_factor_pipeline.factors import _quality_snapshot_report
from examples.data_platform.quant._daily_factor_pipeline.runtime import _ts_for
from examples.data_platform.quant._daily_factor_pipeline.types import Event
from examples.data_platform.quant._daily_factor_pipeline.types import FactorRow
from examples.data_platform.quant._daily_factor_pipeline.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _make_quality_snapshot_step() -> object:
    """Make quality snapshot step."""

    @step(name="quality_snapshot", inputs=("daily_snapshot",), outputs=("quality_snapshot",))
    def quality_snapshot(rows: list[Row]) -> dict[str, object]:
        return _quality_snapshot_report(rows)

    return quality_snapshot


def _make_build_cdc_step(*, checkpoint_path: Path, trade_date: str) -> object:
    """Make build cdc step."""

    @step(name="build_cdc", inputs=("daily_snapshot",), outputs=("cdc_payload",))
    def build_cdc(snapshot: list[Row]) -> dict[str, object]:
        store = FileCheckpointStore(str(checkpoint_path))
        prev_payload = store.load(CHECKPOINT_KEY) or {}
        prev_rows = prev_payload.get("rows") or []
        ingest_ts = _ts_for(trade_date, 8)
        events = _build_cdc_events(prev_rows, snapshot, table=TABLE_NAME, ingest_ts=ingest_ts)
        normalized = normalize_cdc_events(events)
        store.save(CHECKPOINT_KEY, {"rows": snapshot, "updated_at": ingest_ts})
        zipper_state_path = checkpoint_path.parent / "zipper_state.json"
        zipper_rows = _load_zipper_state(zipper_state_path)
        if not zipper_rows and prev_rows:
            baseline_events = _build_cdc_events(
                [], prev_rows, table=TABLE_NAME, ingest_ts=ingest_ts
            )
            zipper_rows = apply_cdc_events(zipper_rows, baseline_events)
        zipper_rows = apply_cdc_events(zipper_rows, normalized)
        _save_zipper_state(zipper_state_path, zipper_rows, updated_at=_ts_for(trade_date, 9))
        return {
            "events": normalized,
            "checkpoint": build_checkpoint(normalized, table=TABLE_NAME),
            "watermark": build_watermark(normalized, job="a_share_daily", table_name=TABLE_NAME),
            "zipper_rows": zipper_rows,
        }

    return build_cdc


def _make_select_events_step() -> object:
    """Make select events step."""

    @step(name="select_events", inputs=("cdc_payload",), outputs=("cdc_events",))
    def select_events(payload: Mapping[str, object]) -> list[Event]:
        return list(payload.get("events") or [])

    return select_events


def _make_select_checkpoint_step() -> object:
    """Make select checkpoint step."""

    @step(name="select_checkpoint", inputs=("cdc_payload",), outputs=("cdc_checkpoint",))
    def select_checkpoint(payload: Mapping[str, object]) -> dict[str, object]:
        return dict(payload.get("checkpoint") or {})

    return select_checkpoint


def _make_select_watermark_step() -> object:
    """Make select watermark step."""

    @step(name="select_watermark", inputs=("cdc_payload",), outputs=("cdc_watermark",))
    def select_watermark(payload: Mapping[str, object]) -> dict[str, object]:
        return dict(payload.get("watermark") or {})

    return select_watermark


def _make_merge_zipper_step() -> object:
    """Make merge zipper step."""

    @step(name="merge_zipper", inputs=("cdc_payload",), outputs=("zipper_rows",))
    def merge_zipper(payload: Mapping[str, object]) -> list[Row]:
        return list(payload.get("zipper_rows") or [])

    return merge_zipper


def _make_expand_zipper_step() -> object:
    """Make expand zipper step."""

    @step(name="expand_zipper", inputs=("zipper_rows",), outputs=("zipper_expanded",))
    def expand_zipper(rows: list[Row]) -> list[Row]:
        return _expand_zipper_rows(rows)

    return expand_zipper


def _make_compute_factor_step(*, run_context: RunContext, trade_date: str) -> object:
    """Make compute factor step."""

    @step(name="compute_factor", inputs=("zipper_expanded",), outputs=("factor_payload",))
    def compute_factor(rows: list[Row]) -> dict[str, object]:
        as_of_ts = as_of_ts_from_context(run_context)
        return _compute_factors(rows, trade_date=trade_date, as_of_ts=as_of_ts)

    return compute_factor


def _make_select_factor_rows_step() -> object:
    """Make select factor rows step."""

    @step(name="select_factor_rows", inputs=("factor_payload",), outputs=("factor_rows",))
    def select_factor_rows(payload: Mapping[str, object]) -> list[FactorRow]:
        return list(payload.get("rows") or [])

    return select_factor_rows


def _make_quality_factor_step() -> object:
    """Make quality factor step."""

    @step(name="quality_factor", inputs=("factor_rows",), outputs=("quality_factor",))
    def quality_factor(rows: list[FactorRow]) -> dict[str, object]:
        return _quality_factor_report(rows)

    return quality_factor


def _make_select_factor_stats_step() -> object:
    """Make select factor stats step."""

    @step(name="select_factor_stats", inputs=("factor_payload",), outputs=("factor_stats",))
    def select_factor_stats(payload: Mapping[str, object]) -> dict[str, object]:
        return dict(payload.get("stats") or {})

    return select_factor_stats
