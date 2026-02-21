# 16 Advanced Optimizations: Streaming and CEP

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-16.02 Advanced Streaming and CEP Patterns

Goal: keep low latency under high throughput while preserving consistency.

Practices:

- Store event_time and ingest_time; use event_time as the contract.
- Use disorder windows and watermarks, but avoid over-buffering.
- Separate state engines from CEP rules to reduce complexity.
- Decouple critical metric streams from derived streams to limit backpressure.

Risk controls:

- CEP rules require replay validation and versioning.
- Roll out rule changes in canary mode.
