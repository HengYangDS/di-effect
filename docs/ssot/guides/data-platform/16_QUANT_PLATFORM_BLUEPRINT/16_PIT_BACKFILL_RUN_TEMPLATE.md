# PIT Backfill Run Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a minimal, auditable backfill run template for PIT datasets.

Backfill request (inputs):

```yaml
run:
  dataset_id: ds://market/minute_pit
  backfill.window: 2026-02-01/2026-02-02
  backfill.event_window: PT2H
  backfill.max_runs: 2
  backfill.late_policy: patch
  checkpoint.key: market_ticks:offset
  release.version: 2026.1
  ownership.team: platform
```

Backfill pipeline metadata (example):

```yaml
metadata:
  catalog.name: minute_pit_backfill
  catalog.owner: data-platform
  catalog.tier: gold
  dataset.id: ds://market/minute_pit
  dataset.tier: gold
  governance.classification: internal
  ownership.team: platform
  quality.profile: governance
  backfill.window: 2026-02-01/2026-02-02
  backfill.event_window: PT2H
  backfill.max_runs: 2
  backfill.late_policy: patch
  release.version: 2026.1
```

Backfill steps (minimal):

1. Freeze patch writes for the target window.
1. Recompute minute bars from tick/quote sources.
1. Write patch rows with incremented `patch_version`.
1. Validate `quality.pass`, `pit.gap.count`, and parity diff.
1. Resume patch writes and emit lineage + audit events.

Outputs and evidence:

- Diff report: `quality.diff_pct`, `data.volume.rows`.
- Audit events: `audit.backfill_started`, `audit.backfill_completed`.
- Data map update: `catalog.status=green` when checks pass.

Notes:

- Keep backfill windows small; avoid overlapping runs.
- Always include `release.version` and `ownership.team` in audit payloads.
