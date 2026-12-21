"""Tests for Kafka event normalization."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.cdc.events.normalize import normalize_cdc_event
from di_effect_data.cdc.state.zipper import merge_cdc_events
from di_effect_data.io.streaming.kafka.events import build_kafka_events

# ============================================================================
# Private Helpers
# ============================================================================


class _Message:
    def __init__(
        self,
        value: object,
        key: object = b"k1",
        topic: str = "orders",
        partition: int = 0,
        offset: int = 1,
        timestamp: object = 1_700_000_000_000,
    ) -> None:
        self.value = value
        self.key = key
        self.topic = topic
        self.partition = partition
        self.offset = offset
        self.timestamp = timestamp
        self.headers: list[tuple[str, bytes]] | None = None


# ============================================================================
# Tests
# ============================================================================


def test_build_kafka_events_json_auto() -> None:
    messages = [
        _Message(b'{"pk":"1","op":"c","source_ts":"2026-01-01T00:00:00","payload":{"x":1}}')
    ]
    events = build_kafka_events(messages, value_format="auto")
    assert events[0]["pk"] == "1"
    assert events[0]["op"] == "c"
    assert events[0]["kafka.topic"] == "orders"
    assert events[0]["ingest_ts"] == "2023-11-14T22:13:20"


def test_build_kafka_events_non_json_payload() -> None:
    messages = [_Message(b"hello")]
    events = build_kafka_events(messages, value_format="auto")
    assert events[0]["payload"] == "hello"
    assert events[0]["op"] == "c"


def test_build_kafka_events_text_format() -> None:
    messages = [_Message(b"hello")]
    events = build_kafka_events(messages, value_format="text")
    assert events[0]["payload"] == "hello"


def test_build_kafka_events_invalid_json_falls_back() -> None:
    messages = [_Message(b"{bad json")]
    events = build_kafka_events(messages, value_format="auto")
    assert events[0]["payload"] == "{bad json"


def test_build_kafka_events_auto_non_string_payload() -> None:
    messages = [_Message(123)]
    events = build_kafka_events(messages, value_format="auto")
    assert events[0]["payload"] == 123


def test_build_kafka_events_parses_json() -> None:
    messages = [_Message('{"pk":"1","value":2}')]
    events = build_kafka_events(messages, value_format="json")
    assert events[0]["pk"] == "1"
    assert events[0]["value"] == 2


def test_build_kafka_events_json_mapping_payload() -> None:
    messages = [_Message({"pk": "1", "value": 3})]
    events = build_kafka_events(messages, value_format="json")
    assert events[0]["pk"] == "1"
    assert events[0]["value"] == 3


def test_kafka_event_metadata_fields() -> None:
    message = _Message(b"hello", key=42, timestamp=1_700_000_000_000)
    message.headers = [("k", b"v")]
    events = build_kafka_events([message], value_format="text")
    event = events[0]
    assert event["pk"] == "42"
    assert event["op"] == "c"
    assert event["source_ts"] == "2023-11-14T22:13:20"
    assert event["ingest_ts"] == "2023-11-14T22:13:20"
    assert event["kafka.headers"] == [("k", b"v")]


def test_kafka_event_no_timestamp() -> None:
    message = _Message(b"hello", timestamp="bad")
    events = build_kafka_events([message], value_format="text")
    assert "source_ts" not in events[0]
    assert "ingest_ts" not in events[0]


def test_kafka_event_missing_timestamp() -> None:
    message = _Message(b"hello", timestamp=None)
    events = build_kafka_events([message], value_format="text")
    assert "source_ts" not in events[0]
    assert "ingest_ts" not in events[0]


def test_kafka_event_normalizes_with_the_broker_timestamp_as_arrival() -> None:
    message = _Message(b'{"pk":"1","op":"c","payload":{"x":1}}', timestamp=1_767_225_600_000)
    event = build_kafka_events([message], value_format="auto")[0]
    normalized = normalize_cdc_event(event)
    assert normalized["source_ts"] == "2026-01-01T00:00:00"
    assert normalized["ingest_ts"] == "2026-01-01T00:00:00"
    assert normalized["known_from"] == "2026-01-01T00:00:00"
    assert merge_cdc_events([event])[0]["known_from"] == "2026-01-01T00:00:00"


def test_kafka_payload_ingest_time_is_kept() -> None:
    message = _Message(
        b'{"pk":"1","op":"c","source_ts":"2026-01-01T00:00:00",'
        b'"ingest_ts":"2026-01-01T00:00:05","payload":{"x":1}}',
        timestamp=1_767_225_600_000,
    )
    event = build_kafka_events([message], value_format="auto")[0]
    assert event["ingest_ts"] == "2026-01-01T00:00:05"


def test_kafka_event_without_key() -> None:
    message = _Message('{"value": 1}')
    message.key = None
    events = build_kafka_events([message], value_format="json")
    assert "pk" not in events[0]


def test_build_kafka_events_unknown_format_passthrough() -> None:
    messages = [_Message(b"hello")]
    events = build_kafka_events(messages, value_format="binary")
    assert events[0]["payload"] == "hello"


def test_kafka_message_poll_collects() -> None:
    messages = [_Message(b'{"pk":"1"}'), _Message(b'{"pk":"2"}')]
    events = build_kafka_events(messages, value_format="json")
    assert len(events) == 2
