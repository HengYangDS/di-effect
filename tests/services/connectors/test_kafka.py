"""Service test of the Kafka factories: one message through a real broker."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Mapping

from di_effect_orchestration.stream.kafka import create_kafka_consumer
from di_effect_orchestration.stream.kafka import create_kafka_producer

# ============================================================================
# Tests
# ============================================================================


def test_kafka_round_trip(integration_stack: Mapping[str, str]) -> None:
    bootstrap = f"127.0.0.1:{integration_stack['DI_EFFECT_IT_KAFKA_PORT']}"
    topic = f"round-trip-{uuid.uuid4().hex}"
    payload = uuid.uuid4().hex.encode()

    producer = create_kafka_producer(bootstrap_servers=bootstrap, acks="all")
    try:
        metadata = producer.send(topic, key=b"round-trip", value=payload).get(timeout=30)
    finally:
        producer.close()

    consumer = create_kafka_consumer(
        [topic],
        bootstrap_servers=bootstrap,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=30_000,
    )
    try:
        record = next(consumer, None)
    finally:
        consumer.close()

    assert record is not None, f"no message on {topic} within 30 s"
    assert (record.topic, record.partition, record.offset) == (
        topic,
        metadata.partition,
        metadata.offset,
    )
    assert (record.key, record.value) == (b"round-trip", payload)
