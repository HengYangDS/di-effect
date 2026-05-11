"""Tests for Kafka streaming step builders."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.streaming.kafka.steps import kafka_source_step

# ============================================================================
# Tests
# ============================================================================


def test_kafka_source_step_builds_metadata() -> None:
    step = kafka_source_step(
        name='ingest',
        topics=['orders'],
        bootstrap_servers='localhost:9092',
        outputs=('ds://stream/orders',),
    )
    assert step.metadata['source.params']['topics'] == ['orders']
    assert step.metadata['source.params']['bootstrap_servers'] == 'localhost:9092'


def test_kafka_source_step_with_group_and_metadata() -> None:
    step = kafka_source_step(
        name='ingest',
        topics=['orders'],
        bootstrap_servers='localhost:9092',
        group_id='group-1',
        metadata={'x': 1},
    )
    assert step.metadata['source.params']['group_id'] == 'group-1'
    assert step.metadata['x'] == 1
