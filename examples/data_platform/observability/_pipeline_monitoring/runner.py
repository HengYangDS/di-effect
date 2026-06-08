"""Payload builders for the pipeline monitoring example."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.artifacts.snapshots.monitoring import build_monitoring_snapshot
from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.checkpoint import build_watermark
from di_effect_data.cdc.state.metrics import compute_cdc_metrics
from di_effect_data.cdc.state.zipper import merge_cdc_events
from examples.data_platform.observability._pipeline_monitoring.constants import CHECKPOINT_TABLE
from examples.data_platform.observability._pipeline_monitoring.constants import MERGE_END_TS
from examples.data_platform.observability._pipeline_monitoring.constants import MERGE_START_TS
from examples.data_platform.observability._pipeline_monitoring.constants import (
    MONITORING_SNAPSHOT_TIME,
)
from examples.data_platform.observability._pipeline_monitoring.constants import RUNS_FAILED
from examples.data_platform.observability._pipeline_monitoring.constants import RUNS_TOTAL
from examples.data_platform.observability._pipeline_monitoring.constants import SNAPSHOT_TIME
from examples.data_platform.observability._pipeline_monitoring.constants import WATERMARK_JOB
from examples.data_platform.observability._pipeline_monitoring.constants import WATERMARK_TABLE
from examples.data_platform.observability._pipeline_monitoring.pipeline import (
    build_pipeline_monitoring_spec,
)

if TYPE_CHECKING:
    from examples.data_platform.observability._pipeline_monitoring.types import Event

# ============================================================================
# Private Helpers
# ============================================================================


def _build_pipeline_monitoring_payload() -> dict[str, object]:
    """Build the pipeline monitoring payload."""
    spec = build_pipeline_monitoring_spec()
    snapshot = build_data_map_snapshot(spec, snapshot_time=SNAPSHOT_TIME)

    events: list[Event] = [
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'c',
            'source_ts': '2026-01-02T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-02T09:00:01',
            'payload': {'symbol': '600000.SH', 'close': 10.0},
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'c',
            'source_ts': '2026-01-02T09:05:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-02T09:05:02',
            'payload': {'symbol': '000001.SZ', 'close': 13.4},
        },
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'u',
            'source_ts': '2026-01-02T10:00:00',
            'source_seq': 3,
            'ingest_ts': '2026-01-02T10:00:02',
            'payload': {'symbol': '600000.SH', 'close': 10.2},
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'd',
            'source_ts': '2026-01-02T10:10:00',
            'source_seq': 4,
            'ingest_ts': '2026-01-02T10:10:03',
            'payload': None,
        },
    ]

    zipper = merge_cdc_events(events)
    checkpoint = build_checkpoint(events, table=CHECKPOINT_TABLE)
    watermark = build_watermark(events, job=WATERMARK_JOB, table_name=WATERMARK_TABLE)
    metrics = compute_cdc_metrics(events)
    monitoring = build_monitoring_snapshot(
        cdc_events=events,
        merge_start_ts=MERGE_START_TS,
        merge_end_ts=MERGE_END_TS,
        runs_total=RUNS_TOTAL,
        runs_failed=RUNS_FAILED,
        snapshot_time=MONITORING_SNAPSHOT_TIME,
    )

    return {
        'name': spec.name,
        'datasets': len(snapshot['datasets']),
        'lineage': len(snapshot['lineage']),
        'zipper_rows': len(zipper),
        'checkpoint': checkpoint,
        'watermark': watermark,
        'metrics': metrics,
        'monitoring': monitoring,
    }


def _build_pipeline_monitoring_payload_summary() -> dict[str, object]:
    """Build the pipeline monitoring payload summary."""
    payload = _build_pipeline_monitoring_payload()
    payload['example_subject'] = 'pipeline_monitoring'
    return payload
