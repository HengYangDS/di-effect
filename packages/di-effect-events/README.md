# di-effect-events

Event sourcing helpers for di-effect.

Focus:
- Event metadata normalization
- In-memory event store utilities
- Optional Kafka/Postgres adapters

Public API notes:
- `di_effect_events.events.new_event` creates normalized events.
- `di_effect_events.events.InMemoryEventStore` provides a simple event store.
- `di_effect_events.adapters.kafka_publish_event` publishes events to Kafka.
- `di_effect_events.adapters.PostgresEventStore` provides a Postgres-backed store.
