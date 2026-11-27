"""Runner for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.cdc_pit._binlog_realtime.checkpoints import _checkpoint_consistency
from examples.data_platform.cdc_pit._binlog_realtime.io import _build_io_manager
from examples.data_platform.cdc_pit._binlog_realtime.pipeline import build_binlog_cdc_spec

# ============================================================================
# Public API
# ============================================================================


def run_binlog_cdc_demo() -> dict[str, object]:
    """Run the binlog CDC PIT example and return key metrics."""
    return _build_binlog_cdc_payload()


# ============================================================================
# Private Helpers
# ============================================================================


def _run_binlog_cdc_etl() -> dict[str, object]:
    """Run binlog cdc etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        io_manager = _build_io_manager()
        spec = build_binlog_cdc_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        bars_zipper_path = base_dir / "a_share_daily_bars_zipper.json"
        fundamentals_zipper_path = base_dir / "a_share_fundamentals_zipper.json"
        bars_checkpoint_path = base_dir / "cdc_checkpoint_daily_bars.json"
        fundamentals_checkpoint_path = base_dir / "cdc_checkpoint_fundamentals.json"
        stream_checkpoint_path = base_dir / "cdc_checkpoint_stream.json"
        metrics_path = base_dir / "cdc_metrics.json"
        bars_zipper_rows = result.datasets.get("daily_bars_zipper") or []
        fundamentals_zipper_rows = result.datasets.get("fundamentals_zipper") or []
        metrics = result.datasets.get("cdc_metrics") or {}
        bars_checkpoint = result.datasets.get("daily_bars_checkpoint") or {}
        fundamentals_checkpoint = result.datasets.get("fundamentals_checkpoint") or {}
        stream_checkpoint = result.datasets.get("stream_checkpoint") or {}
        checkpoint_consistency = _checkpoint_consistency(
            stream_checkpoint=stream_checkpoint,
            bars_checkpoint=bars_checkpoint,
            fundamentals_checkpoint=fundamentals_checkpoint,
        )
        return {
            "name": spec.name,
            "edges": spec.edges,
            "mermaid": export_mermaid(spec),
            "rows_in": len(result.datasets.get("cdc_events") or []),
            "zipper_rows": {
                "daily_bars": len(bars_zipper_rows),
                "fundamentals": len(fundamentals_zipper_rows),
            },
            "metrics": metrics,
            "checkpoints": {
                "daily_bars": bars_checkpoint,
                "fundamentals": fundamentals_checkpoint,
                "stream": stream_checkpoint,
            },
            "checkpoint_consistency": checkpoint_consistency,
            "rows_out": {
                "load_daily_bars_zipper": result.results.get("load_daily_bars_zipper"),
                "load_fundamentals_zipper": result.results.get("load_fundamentals_zipper"),
                "load_daily_bars_checkpoint": result.results.get("load_daily_bars_checkpoint"),
                "load_fundamentals_checkpoint": result.results.get("load_fundamentals_checkpoint"),
                "load_stream_checkpoint": result.results.get("load_stream_checkpoint"),
                "load_metrics": result.results.get("load_metrics"),
            },
            "sinks_written": {
                "daily_bars_zipper": bars_zipper_path.exists(),
                "fundamentals_zipper": fundamentals_zipper_path.exists(),
                "daily_bars_checkpoint": bars_checkpoint_path.exists(),
                "fundamentals_checkpoint": fundamentals_checkpoint_path.exists(),
                "stream_checkpoint": stream_checkpoint_path.exists(),
                "metrics": metrics_path.exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_binlog_cdc_payload() -> dict[str, object]:
    """Build binlog cdc payload."""
    payload = _run_binlog_cdc_etl()
    payload["steps"] = (
        "extract_binlog",
        "route_events",
        "merge_daily_bars_zipper",
        "merge_fundamentals_zipper",
        "select_daily_bars_zipper",
        "select_daily_bars_checkpoint",
        "select_fundamentals_zipper",
        "select_fundamentals_checkpoint",
        "select_metrics",
        "select_stream_checkpoint",
        "load_daily_bars_zipper",
        "load_fundamentals_zipper",
        "load_daily_bars_checkpoint",
        "load_fundamentals_checkpoint",
        "load_stream_checkpoint",
        "load_metrics",
    )
    return payload
