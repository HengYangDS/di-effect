"""Stage 3 streaming + PIT parity PoC (A-share micro-batch)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_core.exceptions.optional import DependencyError
from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.checkpoint import build_watermark
from di_effect_data.cdc.zipper import merge_cdc_events
from di_effect_data.io_runtime import IOManager
from di_effect_data.monitoring import build_monitoring_snapshot
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.streaming import register_kafka_io
from di_effect_stdlib.config.env import get_env
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Event = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_stage3_streaming_spec() -> PipelineSpec:
    """Build the stage 3 streaming pipeline spec."""
    return _build_stage3_streaming_spec()


# ============================================================================
# Helpers
# ============================================================================


@step(
    name='apply_stream_events',
    inputs=('ds://stream/a_share/ticks',),
    outputs=('ds://pit/a_share/ticks_zipper',),
    metadata={
        'source.type': 'kafka',
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['a_share_ticks'],
            'max_messages': 100,
            'timeout_s': 1.0,
            'value.format': 'json',
        },
        'checkpoint.store.type': 'redis',
        'checkpoint.store.uri': 'redis://localhost:6379/0',
        'checkpoint.key': 'a_share_ticks:offset',
    },
)
def _apply_stream_events(events: List[Event]) -> List[Mapping[str, object]]:
    return merge_cdc_events(events)


def _sample_events() -> List[Event]:
    """Sample events."""
    return [
        {
            'pk': '600000.SH',
            'op': 'c',
            'op_ts': '2026-01-03T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-03T09:00:01',
            'payload': {'symbol': '600000.SH', 'price': 10.0, 'volume': 1000},
        },
        {
            'pk': '000001.SZ',
            'op': 'c',
            'op_ts': '2026-01-03T09:00:05',
            'source_seq': 2,
            'ingest_ts': '2026-01-03T09:00:06',
            'payload': {'symbol': '000001.SZ', 'price': 13.5, 'volume': 800},
        },
        {
            'pk': '600000.SH',
            'op': 'u',
            'op_ts': '2026-01-03T09:05:00',
            'source_seq': 3,
            'ingest_ts': '2026-01-03T09:05:01',
            'payload': {'symbol': '600000.SH', 'price': 10.1, 'volume': 1200},
        },
        {
            'pk': '000002.SZ',
            'op': 'c',
            'op_ts': '2026-01-03T09:06:00',
            'source_seq': 4,
            'ingest_ts': '2026-01-03T09:06:02',
            'payload': {'symbol': '000002.SZ', 'price': 8.9, 'volume': 700},
        },
    ]


def _load_stream_events() -> Tuple[List[Event], bool]:
    """Load stream events."""
    bootstrap = get_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP')
    if not bootstrap:
        return _sample_events(), False
    meta = {
        'source.type': 'kafka',
        'source.params': {
            'bootstrap_servers': bootstrap,
            'topics': ['a_share_ticks'],
            'max_messages': 100,
            'timeout_s': 1.0,
            'value.format': 'json',
        },
    }
    try:
        io_manager = IOManager()
        register_kafka_io(io_manager)
        events = io_manager.read(meta)
        if not events:
            return _sample_events(), False
        return events, True
    except DependencyError:
        return _sample_events(), False
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        return _sample_events(), False


def _build_stage3_streaming_spec() -> PipelineSpec:
    run_context = build_run_context(
        trade_date='2026-01-03',
        frequency='tick',
        mode='incremental',
    )
    return (
        pipeline(
            'a_share_stage3_streaming',
            metadata={
                'trigger.type': 'event',
                'trigger.source': 'kafka',
                'trigger.event': 'topic://a_share_ticks',
                'obs.freshness_sla_s': 60,
                'dataset.id': 'ds://pit/a_share/ticks_zipper',
                'release.version': '2026.1',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(_apply_stream_events)
        .build()
    )


def _build_stage3_streaming_payload() -> Dict[str, object]:
    spec = _build_stage3_streaming_spec()
    events, streaming_used = _load_stream_events()
    batches = (events[:2], events[2:])
    log: List[Event] = []
    zipper_rows = []
    checkpoint = {}
    watermark = {}
    for batch in batches:
        log.extend(batch)
        zipper_rows = merge_cdc_events(log)
        checkpoint = build_checkpoint(log, table='a_share_ticks')
        watermark = build_watermark(log, job='stream', table_name='a_share_ticks')

    batch_zipper = merge_cdc_events(events)
    parity = zipper_rows == batch_zipper
    step_meta = spec.steps[0].metadata or {}
    max_messages = int(
        (step_meta.get('source.params') or {}).get('max_messages', max(len(events), 1))
    )
    monitoring = build_monitoring_snapshot(
        cdc_events=events,
        merge_start_ts='2026-01-03T09:00:00',
        merge_end_ts='2026-01-03T09:06:03',
        runs_total=2,
        runs_failed=0,
        stream_current=len(events),
        stream_capacity=max_messages,
    )
    return {
        'name': spec.name,
        'streaming_used': streaming_used,
        'batches': len(batches),
        'zipper_rows': len(zipper_rows),
        'parity': parity,
        'checkpoint': checkpoint,
        'watermark': watermark,
        'monitoring': monitoring,
        'trigger': spec.metadata,
        'step_metadata': step_meta,
    }


def _build_stage3_streaming_payload_summary() -> Dict[str, object]:
    payload = _build_stage3_streaming_payload()
    payload['stage'] = 'stage3'
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage3_streaming_payload_summary()
    print('name:', payload['name'])
    print('batches:', payload['batches'])
    print('zipper_rows:', payload['zipper_rows'])
    print('parity:', payload['parity'])
    print('checkpoint:', payload['checkpoint'])
    print('watermark:', payload['watermark'])
    print('monitoring:', payload['monitoring'])
    print('trigger:', payload['trigger'])


if __name__ == '__main__':
    main()
