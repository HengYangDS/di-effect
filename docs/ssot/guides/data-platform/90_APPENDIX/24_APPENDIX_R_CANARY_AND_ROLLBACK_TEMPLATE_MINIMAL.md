# Appendix R: Canary and Rollback Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a simple, consistent release pattern for integrations.

| Field              | Description                         | Example                |
| ------------------ | ----------------------------------- | ---------------------- |
| `release.version`  | new release identifier              | `2.1.0`                |
| `canary.percent`   | % of runs to route to canary        | `10`                   |
| `canary.window`    | observation window (cycles or time) | `3 cycles`             |
| `success.signals`  | must stay green during canary       | `quality.pass=true`    |
| `rollback.trigger` | signal that triggers rollback       | `data.cdc.lag_s` > SLA |
| `rollback.target`  | previous release version            | `2.0.9`                |

Minimal record example:

```yaml
release.version: 2.1.0
canary.percent: 10
canary.window: 3 cycles
success.signals:
  - quality.pass=true
  - data.freshness.s <= obs.freshness_sla_s
rollback.trigger:
  - quality.pass=false
  - data.cdc.lag_s > obs.freshness_sla_s
rollback.target: 2.0.9
```

Notes:

- Use `release.version` for every promotion and rollback.
- Prefer `obs.freshness_sla_s` and `sla.*` thresholds for signals.
- Keep canary aligned with `obs.freshness_sla_s` and `sla.*`.
- Store canary decisions in the audit sink.

---
