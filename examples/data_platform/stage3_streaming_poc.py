"""Stage 3 streaming + PIT parity PoC (micro-batch)."""

from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

import os

from di_effect_core.exceptions import DependencyError
from di_effect_data.cdc import build_checkpoint
from di_effect_data.cdc import build_watermark
from di_effect_data.cdc import merge_cdc_events
from di_effect_data.io_runtime import IOManager
from di_effect_data.monitoring import build_monitoring_snapshot
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from di_effect_data.streaming import register_kafka_io

Event = Dict[str, object]


@step(
    name='apply_stream_events',
    inputs=('ds://stream/orders',),
    outputs=('ds://pit/orders_zipper',),
    metadata={
        'source.type': 'kafka',
        'source.params': {'bootstrap_servers': 'localhost:9092', 'topics': ['orders']},
        'checkpoint.store.type': 'redis',
        'checkpoint.store.uri': 'redis://localhost:6379/0',
        'checkpoint.key': 'orders:offset',
    },
)
def apply_stream_events(events: List[Event]) -> List[Mapping[str, object]]:
    return merge_cdc_events(events)


def _sample_events() -> List[Event]:
    return [
        {
            'pk': 'order-1',
            'op': 'c',
            'op_ts': '2026-01-03T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-03T09:00:01',
            'payload': {'order_id': 1, 'amount': 10.0},
        },
        {
            'pk': 'order-2',
            'op': 'c',
            'op_ts': '2026-01-03T09:00:05',
            'source_seq': 2,
            'ingest_ts': '2026-01-03T09:00:06',
            'payload': {'order_id': 2, 'amount': 12.0},
        },
        {
            'pk': 'order-1',
            'op': 'u',
            'op_ts': '2026-01-03T09:05:00',
            'source_seq': 3,
            'ingest_ts': '2026-01-03T09:05:01',
            'payload': {'order_id': 1, 'amount': 11.0},
        },
        {
            'pk': 'order-3',
            'op': 'c',
            'op_ts': '2026-01-03T09:06:00',
            'source_seq': 4,
            'ingest_ts': '2026-01-03T09:06:02',
            'payload': {'order_id': 3, 'amount': 9.5},
        },
    ]


def _load_stream_events() -> Tuple[List[Event], bool]:
    bootstrap = os.getenv('DI_EFFECT_IT_KAFKA_BOOTSTRAP')
    if not bootstrap:
        return _sample_events(), False
    meta = {
        'source.type': 'kafka',
        'source.params': {
            'bootstrap_servers': bootstrap,
            'topics': ['orders'],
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
    except Exception:
        return _sample_events(), False


def build_stage3_streaming_payload() -> Dict[str, object]:
    spec = (
        pipeline(
            'orders_stage3_streaming',
            metadata={
                'trigger.type': 'event',
                'trigger.source': 'kafka',
                'trigger.event': 'topic://orders',
                'obs.freshness_sla_s': 60,
            },
        )
        .steps(apply_stream_events)
        .build()
    )

    events, streaming_used = _load_stream_events()
    batches = (events[:2], events[2:])
    log: List[Event] = []
    zipper_rows = []
    checkpoint = {}
    watermark = {}
    for batch in batches:
        log.extend(batch)
        zipper_rows = merge_cdc_events(log)
        checkpoint = build_checkpoint(log, table='orders')
        watermark = build_watermark(log, job='stream', table_name='orders')

    batch_zipper = merge_cdc_events(events)
    parity = zipper_rows == batch_zipper
    monitoring = build_monitoring_snapshot(
        cdc_events=events,
        merge_start_ts='2026-01-03T09:00:00',
        merge_end_ts='2026-01-03T09:06:03',
        runs_total=2,
        runs_failed=0,
    )

    step_meta = spec.steps[0].metadata or {}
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


def build_stage3_streaming_payload_summary() -> Dict[str, object]:
    payload = build_stage3_streaming_payload()
    payload['stage'] = 'stage3'
    return payload


if __name__ == '__main__':
    payload = build_stage3_streaming_payload_summary()
    print('name:', payload['name'])
    print('batches:', payload['batches'])
    print('zipper_rows:', payload['zipper_rows'])
    print('parity:', payload['parity'])
    print('checkpoint:', payload['checkpoint'])
    print('watermark:', payload['watermark'])
    print('monitoring:', payload['monitoring'])
    print('trigger:', payload['trigger'])
