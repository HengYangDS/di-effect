"""Integration skeletons for the broker client factories (env/default + stub fallback)."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.messaging.kafka import create_kafka_consumer
from di_effect_adapters.messaging.kafka import create_kafka_producer
from di_effect_adapters.messaging.rabbitmq import create_rabbitmq_connection
from di_effect_core.optional.core import optional
from tests._connector_integration_fixtures import _env_or_default
from tests._connector_integration_fixtures import _require_real
from tests._connector_integration_fixtures import _skip_if
from tests._connector_integration_fixtures import _StubConnection
from tests._connector_integration_fixtures import _use_real

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

# ============================================================================
# Private Helpers
# ============================================================================


class _StubKafkaModule:
    class KafkaConsumer:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.closed = False

        def close(self) -> None:
            self.closed = True

    class KafkaProducer:
        def __init__(self, **_kwargs: object) -> None:
            self.closed = False

        def close(self) -> None:
            self.closed = True


class _StubPikaModule:
    class URLParameters:
        def __init__(self, url: object) -> None:
            self.url = url

    class BlockingConnection(_StubConnection):
        def __init__(self, _params: object) -> None:
            super().__init__("rabbitmq")


# ============================================================================
# Tests
# ============================================================================


def test_kafka_clients_integration() -> None:
    _skip_if("DI_EFFECT_IT_SKIP_KAFKA", "kafka skipped via DI_EFFECT_IT_SKIP_KAFKA")
    bootstrap = _env_or_default("DI_EFFECT_IT_KAFKA_BOOTSTRAP", "localhost:9092")
    option = optional("kafka-python", import_path="kafka")
    module = _require_real(option, "kafka") if _use_real() else _StubKafkaModule()
    consumer = create_kafka_consumer(
        ["events"],
        module=module,
        bootstrap_servers=bootstrap,
        group_id="di-effect-it",
        api_version_auto_timeout_ms=1000,
        request_timeout_ms=15000,
        consumer_timeout_ms=1000,
        max_poll_records=1,
    )
    producer = create_kafka_producer(
        module=module,
        bootstrap_servers=bootstrap,
        request_timeout_ms=1000,
    )
    consumer_close = getattr(consumer, "close", None)
    if callable(consumer_close):
        consumer_close()
    producer_close = getattr(producer, "close", None)
    if callable(producer_close):
        producer_close()


def test_rabbitmq_connection_integration() -> None:
    _skip_if("DI_EFFECT_IT_SKIP_RABBITMQ", "rabbitmq skipped via DI_EFFECT_IT_SKIP_RABBITMQ")
    url = _env_or_default("DI_EFFECT_IT_RABBITMQ_URL", "amqp://localhost:5672")
    option = optional("pika")
    module = _require_real(option, "pika") if _use_real() else _StubPikaModule()
    connection = create_rabbitmq_connection(url, module=module)
    closer = getattr(connection, "close", None)
    if callable(closer):
        closer()
