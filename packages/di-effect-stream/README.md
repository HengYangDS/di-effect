# di-effect-stream

Streaming helpers for di-effect.

Focus:
- Message-scoped context bindings
- Consumer wrapper utilities
- Kafka and RabbitMQ connector helpers

Public API notes:
- `di_effect_stream.scopes.scope.stream_scope` manages per-message scope bindings.
- `di_effect_stream.scopes.scope.wrap_consumer` and `wrap_async_consumer` are framework-agnostic.
- `di_effect_stream.scopes.core.stream_context_from_headers` and `stream_context_from_message` build StreamContext from inputs.
- `di_effect_stream.kafka.create_kafka_consumer` and `create_kafka_producer` build kafka-python clients.
- `di_effect_stream.rabbitmq.create_rabbitmq_connection` builds a pika connection.
