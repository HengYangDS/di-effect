# Connector Consistency Standard

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep connectors behaviorally consistent.

| Aspect      | Standard           | Notes              |
| ----------- | ------------------ | ------------------ |
| Errors      | classify by type   | retry vs fail      |
| Idempotency | required for sinks | use `sink.mode`    |
| Timeouts    | explicit           | no hidden defaults |
