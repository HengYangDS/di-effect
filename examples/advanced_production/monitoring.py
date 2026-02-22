"""Stage 1 monitoring + data map PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.checkpoint import build_watermark
from di_effect_data.cdc.metrics import compute_cdc_metrics
from di_effect_data.cdc.zipper import merge_cdc_events
from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.monitoring import build_monitoring_snapshot
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Event = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_stage1_monitoring_spec() -> PipelineSpec:
    """Build the stage 1 monitoring pipeline spec."""
    return _build_stage1_monitoring_spec()


# ============================================================================
# Helpers
# ============================================================================


@step(
    name='normalize_daily_bars',
    inputs=('ds://raw/a_share/daily_bars',),
    outputs=('ds://curated/a_share/daily_bars',),
)
def _normalize_daily_bars(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return rows


def _sample_events() -> List[Event]:
    """Sample events."""
    return [
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'c',
            'op_ts': '2026-01-02T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-02T09:00:01',
            'payload': {'symbol': '600000.SH', 'close': 10.0},
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'c',
            'op_ts': '2026-01-02T09:05:00',
            'source_seq': 2,
            'ingest_ts': '2026-01-02T09:05:02',
            'payload': {'symbol': '000001.SZ', 'close': 13.4},
        },
        {
            'pk': '2026-01-02|600000.SH',
            'op': 'u',
            'op_ts': '2026-01-02T10:00:00',
            'source_seq': 3,
            'ingest_ts': '2026-01-02T10:00:02',
            'payload': {'symbol': '600000.SH', 'close': 10.2},
        },
        {
            'pk': '2026-01-02|000001.SZ',
            'op': 'd',
            'op_ts': '2026-01-02T10:10:00',
            'source_seq': 4,
            'ingest_ts': '2026-01-02T10:10:03',
            'payload': {'symbol': '000001.SZ', 'close': 13.4},
        },
    ]


def _build_stage1_monitoring_spec() -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-02')
    return (
        pipeline(
            'a_share_stage1_monitoring',
            metadata={
                'catalog.owner': 'data-platform',
                'catalog.tier': 'silver',
                'dataset.id': 'ds://curated/a_share/daily_bars',
                'release.version': '2026.1',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(_normalize_daily_bars)
        .build()
    )


def _build_stage1_monitoring_payload() -> Dict[str, object]:
    spec = _build_stage1_monitoring_spec()
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-02T00:00:00')
    events = _sample_events()
    zipper = merge_cdc_events(events)
    checkpoint = build_checkpoint(events, table='a_share_daily_bars')
    watermark = build_watermark(events, job='cdc', table_name='a_share_daily_bars')
    metrics = compute_cdc_metrics(events)
    monitoring = build_monitoring_snapshot(
        cdc_events=events,
        merge_start_ts='2026-01-02T09:00:00',
        merge_end_ts='2026-01-02T10:10:05',
        runs_total=10,
        runs_failed=1,
        snapshot_time=datetime(2026, 1, 2, 11, 0, 0, tzinfo=timezone.utc).strftime(
            '%Y-%m-%dT%H:%M:%S'
        ),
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


def _build_stage1_monitoring_payload_summary() -> Dict[str, object]:
    payload = _build_stage1_monitoring_payload()
    payload['stage'] = 'stage1'
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage1_monitoring_payload_summary()
    print('name:', payload['name'])
    print('datasets:', payload['datasets'])
    print('lineage:', payload['lineage'])
    print('zipper_rows:', payload['zipper_rows'])
    print('checkpoint:', payload['checkpoint'])
    print('watermark:', payload['watermark'])
    print('metrics:', payload['metrics'])
    print('monitoring:', payload['monitoring'])


if __name__ == '__main__':
    main()
