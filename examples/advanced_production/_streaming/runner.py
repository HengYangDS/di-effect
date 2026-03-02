"""Payload builders for the stage 3 streaming example."""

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
from di_effect_data.streaming import register_kafka_io
from di_effect_stdlib.config.env import get_env
from examples.advanced_production._streaming.constants import CHECKPOINT_TABLE
from examples.advanced_production._streaming.constants import KAFKA_BOOTSTRAP_ENV
from examples.advanced_production._streaming.constants import KAFKA_MAX_MESSAGES
from examples.advanced_production._streaming.constants import KAFKA_TIMEOUT_S
from examples.advanced_production._streaming.constants import KAFKA_TOPICS
from examples.advanced_production._streaming.constants import KAFKA_VALUE_FORMAT
from examples.advanced_production._streaming.constants import MERGE_END_TS
from examples.advanced_production._streaming.constants import MERGE_START_TS
from examples.advanced_production._streaming.constants import RUNS_FAILED
from examples.advanced_production._streaming.constants import RUNS_TOTAL
from examples.advanced_production._streaming.constants import WATERMARK_JOB
from examples.advanced_production._streaming.constants import WATERMARK_TABLE
from examples.advanced_production._streaming.pipeline import build_stage3_streaming_spec
from examples.advanced_production._streaming.types import Event

# ============================================================================
# Public API
# ============================================================================


def _build_stage3_streaming_payload() -> Dict[str, object]:
    """Build stage3 streaming payload."""
    spec = build_stage3_streaming_spec()
    events, streaming_used = _load_stream_events()
    batches = (events[:2], events[2:])
    log: List[Event] = []
    zipper_rows: List[Mapping[str, object]] = []
    checkpoint: Dict[str, object] = {}
    watermark: Dict[str, object] = {}
    for batch in batches:
        log.extend(batch)
        zipper_rows = merge_cdc_events(log)
        checkpoint = build_checkpoint(log, table=CHECKPOINT_TABLE)
        watermark = build_watermark(log, job=WATERMARK_JOB, table_name=WATERMARK_TABLE)

    batch_zipper = merge_cdc_events(events)
    parity = zipper_rows == batch_zipper
    step_meta = spec.steps[0].metadata or {}
    max_messages = int(
        (step_meta.get('source.params') or {}).get('max_messages', max(len(events), 1))
    )
    monitoring = build_monitoring_snapshot(
        cdc_events=events,
        merge_start_ts=MERGE_START_TS,
        merge_end_ts=MERGE_END_TS,
        runs_total=RUNS_TOTAL,
        runs_failed=RUNS_FAILED,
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
    """Build stage3 streaming payload summary."""
    payload = _build_stage3_streaming_payload()
    payload['stage'] = 'stage3'
    return payload


# ============================================================================
# Helpers
# ============================================================================


def _sample_events() -> List[Event]:
    """Sample events."""
    return [
        {
            'pk': '600000.SH',
            'op': 'c',
            'source_ts': '2026-01-03T09:00:00',
            'source_seq': 1,
            'ingest_ts': '2026-01-03T09:00:01',
            'payload': {'symbol': '600000.SH', 'price': 10.0, 'volume': 1000},
        },
        {
            'pk': '000001.SZ',
            'op': 'c',
            'source_ts': '2026-01-03T09:00:05',
            'source_seq': 2,
            'ingest_ts': '2026-01-03T09:00:06',
            'payload': {'symbol': '000001.SZ', 'price': 13.5, 'volume': 800},
        },
        {
            'pk': '600000.SH',
            'op': 'u',
            'source_ts': '2026-01-03T09:05:00',
            'source_seq': 3,
            'ingest_ts': '2026-01-03T09:05:01',
            'payload': {'symbol': '600000.SH', 'price': 10.1, 'volume': 1200},
        },
        {
            'pk': '000002.SZ',
            'op': 'c',
            'source_ts': '2026-01-03T09:06:00',
            'source_seq': 4,
            'ingest_ts': '2026-01-03T09:06:02',
            'payload': {'symbol': '000002.SZ', 'price': 8.9, 'volume': 700},
        },
    ]


def _load_stream_events() -> Tuple[List[Event], bool]:
    """Load stream events."""
    bootstrap = get_env(KAFKA_BOOTSTRAP_ENV)
    if not bootstrap:
        return _sample_events(), False
    meta = {
        'source.type': 'kafka',
        'source.params': {
            'bootstrap_servers': bootstrap,
            'topics': KAFKA_TOPICS,
            'max_messages': KAFKA_MAX_MESSAGES,
            'timeout_s': KAFKA_TIMEOUT_S,
            'value.format': KAFKA_VALUE_FORMAT,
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
