---
Status: stable
Date: 2026-04-14
---

# Observability Package Detail

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Package: di-effect-observability

- Hook adapters for core events (dependency resolve, scope enter/exit).
- OpenTelemetry integration (traces, metrics).
- Prometheus exporters.
- Structured logging adapters for structlog.

Core provides hook contracts and data payloads only; the extension owns all exporters and sinks.
