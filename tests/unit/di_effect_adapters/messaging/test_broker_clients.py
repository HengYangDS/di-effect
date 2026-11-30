"""Tests for the Kafka and RabbitMQ client factories."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.messaging.kafka import create_kafka_consumer
from di_effect_adapters.messaging.kafka import create_kafka_producer
from di_effect_adapters.messaging.rabbitmq import create_rabbitmq_connection

# ============================================================================
# Tests
# ============================================================================


def test_create_kafka_consumer_uses_kafka_consumer() -> None:
    calls = []

    class FakeKafka:
        class KafkaConsumer:
            def __init__(self, *topics: object, **kwargs: object) -> None:
                calls.append((topics, kwargs))

    consumer = create_kafka_consumer(["orders", "users"], module=FakeKafka, group_id="g1")
    assert isinstance(consumer, FakeKafka.KafkaConsumer)
    assert calls == [(("orders", "users"), {"group_id": "g1"})]


def test_create_kafka_consumer_rejects_empty() -> None:
    with pytest.raises(ValueError):
        create_kafka_consumer([], module=object())


def test_create_kafka_consumer_requires_class() -> None:
    class FakeKafka:
        KafkaConsumer = None

    with pytest.raises(AttributeError):
        create_kafka_consumer(["orders"], module=FakeKafka)


def test_create_kafka_producer_uses_kafka_producer() -> None:
    calls = []

    class FakeKafka:
        class KafkaProducer:
            def __init__(self, **kwargs: object) -> None:
                calls.append(kwargs)

    producer = create_kafka_producer(module=FakeKafka, linger_ms=10)
    assert isinstance(producer, FakeKafka.KafkaProducer)
    assert calls == [{"linger_ms": 10}]


def test_create_kafka_producer_requires_class() -> None:
    class FakeKafka:
        KafkaProducer = None

    with pytest.raises(AttributeError):
        create_kafka_producer(module=FakeKafka)


def test_create_rabbitmq_connection_uses_pika() -> None:
    calls = []

    class FakePika:
        class URLParameters:
            def __init__(self, url: object) -> None:
                self.url = url

        class BlockingConnection:
            def __init__(self, params: object) -> None:
                calls.append(params.url)

    connection = create_rabbitmq_connection("amqp://guest:guest@localhost/", module=FakePika)
    assert isinstance(connection, FakePika.BlockingConnection)
    assert calls == ["amqp://guest:guest@localhost/"]


def test_create_rabbitmq_connection_requires_url_parameters() -> None:
    class FakePika:
        URLParameters = None
        BlockingConnection = object

    with pytest.raises(AttributeError):
        create_rabbitmq_connection("amqp://guest:guest@localhost/", module=FakePika)


def test_create_rabbitmq_connection_requires_blocking_connection() -> None:
    class FakePika:
        class URLParameters:
            def __init__(self, url: object) -> None:
                self.url = url

        BlockingConnection = None

    with pytest.raises(AttributeError):
        create_rabbitmq_connection("amqp://guest:guest@localhost/", module=FakePika)
