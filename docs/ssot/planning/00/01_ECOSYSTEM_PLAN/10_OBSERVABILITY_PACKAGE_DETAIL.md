# 10. Observability Package Detail

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_ECOSYSTEM_PLAN.md](../01_ECOSYSTEM_PLAN.md)

Package: di-effect-observability

- Hook adapters for core events (dependency resolve, scope enter/exit).
- OpenTelemetry integration (traces, metrics).
- Prometheus exporters.
- Structured logging adapters for structlog.

Core provides hook contracts and data payloads only; the extension owns all exporters and sinks.

---
