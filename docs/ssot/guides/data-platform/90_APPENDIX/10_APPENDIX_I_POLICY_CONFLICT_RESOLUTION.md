# Appendix I: Policy Conflict Resolution

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Define deterministic precedence when policies collide.

Key takeaways:

- Step metadata overrides pipeline metadata.
- Conflicts are surfaced as warnings or errors.

Canonical example (precedence + conflict):

```yaml
pipeline_meta:
  resource.concurrency: 8
  sla.max_duration_s: 3600
  trigger.type: event
  trigger.event: ds://orders_raw
step_meta:
  resource.concurrency: 2
  sla.max_duration_s: 900
```

Effective result:

- `resource.concurrency` -> 2 (lower bound)
- `sla.max_duration_s` -> 900 (lower bound)
- `trigger.*` -> inherited from pipeline (step omitted)
- No deep-merge of complex values; key-level replacement only

Precedence:

- Step metadata overrides pipeline metadata for the same key.
- Adapter defaults apply only when metadata is missing.
- Runtime overrides are explicit and should be logged.

| Conflict                                      | Resolution                                    |
| --------------------------------------------- | --------------------------------------------- |
| `resource.concurrency` vs pool limit          | Take lower value                              |
| `sla.max_duration_s` vs task timeout          | Take lower value                              |
| `quality.severity` vs pipeline profile        | Step severity wins                            |
| `partition.granularity` vs schedule           | Schedule must match or fail fast              |
| `schedule` vs `trigger.type=event`            | Fail fast; remove schedule or change trigger  |
| `backfill.window` vs `backfill.event_window`  | Prefer event window when `trigger.type=event` |
| `backfill.max_runs` vs `resource.concurrency` | Take lower value                              |

Notes:

- Conflicts should be visible in validation errors or warnings.
- Prefer fail-fast in CI and warn in runtime.
- Schedule granularity inference uses `croniter` when available (baseline 2020-01-01 UTC), with a
  heuristic fallback when it is not installed.

---
