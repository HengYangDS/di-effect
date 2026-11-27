"""Service test of the RabbitMQ connection factory: one message through a real broker."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Mapping

from di_effect_orchestration.stream.rabbitmq import create_rabbitmq_connection

# ============================================================================
# Tests
# ============================================================================


def test_rabbitmq_round_trip(integration_stack: Mapping[str, str]) -> None:
    env = integration_stack
    url = (
        f"amqp://{env['DI_EFFECT_IT_RABBITMQ_USER']}:{env['DI_EFFECT_IT_RABBITMQ_PASSWORD']}"
        f"@127.0.0.1:{env['DI_EFFECT_IT_RABBITMQ_PORT']}/%2F"
    )
    queue = f"round-trip-{uuid.uuid4().hex}"
    payload = uuid.uuid4().hex.encode()

    writer = create_rabbitmq_connection(url)
    try:
        channel = writer.channel()
        channel.queue_declare(queue=queue, durable=True)
        channel.confirm_delivery()
        channel.basic_publish(exchange="", routing_key=queue, body=payload, mandatory=True)
    finally:
        writer.close()

    reader = create_rabbitmq_connection(url)
    try:
        channel = reader.channel()
        method, _properties, body = channel.basic_get(queue=queue, auto_ack=True)
        channel.queue_delete(queue=queue)
    finally:
        reader.close()

    assert method is not None, f"no message on {queue}"
    assert body == payload
