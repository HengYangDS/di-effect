"""Kafka event normalization helpers.

Responsibility: Decode Kafka payloads and normalize broker metadata into canonical events.
Usage: Import from streaming source readers and focused tests.
Boundary: Event decoding only; consumer management lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Iterable
from collections.abc import Mapping as MappingABC
from datetime import UTC
from datetime import datetime

# ============================================================================
# Types and Constants
# ============================================================================

_Event = dict[str, object]

# ============================================================================
# Definition Bindings
# ============================================================================

_EventList = list[_Event]

# ============================================================================
# Public API
# ============================================================================


def build_kafka_events(messages: Iterable[object], *, value_format: str = "auto") -> _EventList:
    """Convert Kafka messages into canonical event mappings."""
    return [_event_from_message(message, value_format=value_format) for message in messages]


# ============================================================================
# Private Helpers
# ============================================================================


def _decode_value(value: object, *, value_format: str) -> object:
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    if value_format in ("json", "jsonl"):
        if isinstance(value, str):
            return json.loads(value)
        return value
    if value_format == "text":
        return value if isinstance(value, str) else str(value)
    if value_format == "auto":
        if isinstance(value, str):
            stripped = value.lstrip()
            if stripped.startswith(("{", "[")):
                try:
                    return json.loads(value)
                except TypeError, ValueError:
                    return value
        return value
    return value


def _format_kafka_timestamp(timestamp_ms: object | None) -> str | None:
    if timestamp_ms is None:
        return None
    if not isinstance(timestamp_ms, (int, float)):
        return None
    formatted = datetime.fromtimestamp(float(timestamp_ms) / 1000.0, tz=UTC)
    seconds = formatted.strftime("%Y-%m-%dT%H:%M:%S")
    milliseconds = formatted.microsecond // 1000
    return f"{seconds}.{milliseconds:03d}" if milliseconds else seconds


def _event_from_message(message: object, *, value_format: str) -> _Event:
    payload = getattr(message, "value", message)
    payload = _decode_value(payload, value_format=value_format)
    event = dict(payload) if isinstance(payload, MappingABC) else {"payload": payload}

    key = getattr(message, "key", None)
    if key is not None:
        event.setdefault("pk", key.decode("utf-8") if isinstance(key, bytes) else str(key))
    if "op" not in event:
        event["op"] = "c"

    timestamp = getattr(message, "timestamp", None)
    formatted = _format_kafka_timestamp(timestamp)
    if event.get("source_ts") is None and formatted is not None:
        event["source_ts"] = formatted
    # The broker timestamp is the recorded arrival time when the payload carries none.
    if not event.get("ingest_ts") and formatted is not None:
        event["ingest_ts"] = formatted

    partition = getattr(message, "partition", None)
    offset = getattr(message, "offset", None)
    if event.get("source_seq") is None and isinstance(offset, int):
        base = partition if isinstance(partition, int) else 0
        event["source_seq"] = base * 1_000_000_000_000 + offset

    for attr, key_name in (
        ("topic", "kafka.topic"),
        ("partition", "kafka.partition"),
        ("offset", "kafka.offset"),
        ("timestamp", "kafka.timestamp_ms"),
        ("headers", "kafka.headers"),
    ):
        value = getattr(message, attr, None)
        if value is not None:
            event[key_name] = value
    return event
