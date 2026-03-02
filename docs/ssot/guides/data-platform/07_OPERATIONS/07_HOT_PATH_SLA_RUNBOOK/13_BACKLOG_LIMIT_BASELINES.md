# Backlog Limit Baselines

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Define default `backlog_limit_rows` values for patch backlog health scoring.

Defaults (minute_patch):

| Tier   | backlog_limit_rows | Notes                                 |
| ------ | ------------------ | ------------------------------------- |
| Gold   | 100000             | align with P1 patch backlog threshold |
| Silver | 300000             | align with P2 patch backlog threshold |
| Bronze | 1000000            | align with P3 patch backlog threshold |

Rules:

- `backlog_limit_rows` is stored in catalog or data map config, not as a policy key.
- For datasets without patch tables, set `backlog_limit_rows=0` and omit backlog scoring.
- Overrides require the same approval path as SLO overrides and must be time-bounded.

## Sizing Heuristic (Minute Patch)

> **Goal**: Scale `backlog_limit_rows` to dataset size when symbol coverage is known.

Heuristic:

```text
backlog_limit_rows = active_symbols * allowed_backlog_minutes
```

Suggested `allowed_backlog_minutes`:

| Tier   | Minutes | Notes                               |
| ------ | ------- | ----------------------------------- |
| Gold   | 20      | aligns with 5s SLA + fast recovery  |
| Silver | 60      | aligns with P2 patch backlog window |
| Bronze | 200     | best-effort, non-critical           |

Example (5,000 symbols, gold):

```text
backlog_limit_rows = 5000 * 20 = 100000
```

Notes:

- Use `active_symbols` per market or per tenant if isolation is required.
- For non-minute patch tables, use `active_keys * allowed_backlog_windows` where the window matches
  the patch interval.

### Dataset-Class Baselines

> **Goal**: Provide quick defaults by dataset class when symbol coverage is unknown.

Defaults (rows):

| Dataset class    | Gold   | Silver | Bronze  | Notes                                   |
| ---------------- | ------ | ------ | ------- | --------------------------------------- |
| tick/quote patch | 200000 | 600000 | 2000000 | high volume, patch only for late/repair |
| snapshot patch   | 120000 | 360000 | 1200000 | aligns to 1-3 hours of late snapshots   |
| minute patch     | 100000 | 300000 | 1000000 | aligns to tier thresholds               |

Guardrails:

- Do not set `backlog_limit_rows` below the tier thresholds in the alert table.
- For multi-market datasets, use the highest-volume market as the baseline or split by market.
- Re-evaluate quarterly or after a 2x change in `hot.events_per_s`.
