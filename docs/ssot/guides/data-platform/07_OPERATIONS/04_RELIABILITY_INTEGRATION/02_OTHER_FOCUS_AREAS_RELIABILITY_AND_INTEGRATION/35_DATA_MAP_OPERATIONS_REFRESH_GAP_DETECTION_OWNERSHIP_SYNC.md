# Data Map Operations - Refresh, Gap Detection, Ownership Sync

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep the data map accurate and reliable with explicit operational runbooks.

Key takeaways:

- Refresh pipelines are scheduled and monitored like production jobs.
- Gap detection compares expected vs emitted lineage.
- Ownership sync is enforced before prod promotion for gold tier.

Refresh jobs (minimal):

| Job                   | Cadence | Input                               | Output               | Owner    |
| --------------------- | ------- | ----------------------------------- | -------------------- | -------- |
| Catalog sync          | hourly  | script registry + pipeline registry | catalog entities     | platform |
| Lineage consolidation | hourly  | lineage events + DAG edges          | lineage edges        | platform |
| Search index refresh  | hourly  | catalog + lineage snapshot          | search index         | platform |
| Ownership sync        | daily   | `ownership.team` + `catalog.owner`  | normalized ownership | platform |

Gap detection rules:

| Rule                           | Signal                  | Action         | Notes                       |
| ------------------------------ | ----------------------- | -------------- | --------------------------- |
| Missing expected lineage edges | `lineage.gap.count`     | alert + replay | compare expected vs emitted |
| Low coverage for gold tier     | `lineage.coverage_pct`  | page + freeze  | block prod promotion        |
| Stale lineage snapshot         | `lineage.refresh.lag_s` | resync job     | refresh cadence breach      |
| Stale catalog snapshot         | `catalog.refresh.lag_s` | resync job     | refresh cadence breach      |

Ownership sync rules:

| Rule                            | Signal                   | Action                  | Notes                     |
| ------------------------------- | ------------------------ | ----------------------- | ------------------------- |
| Missing owner for gold datasets | `catalog.owner.missing`  | block prod + notify     | must set `catalog.owner`  |
| Owner mismatch vs registry      | `ownership.drift.count`  | open ticket + reconcile | registry vs catalog       |
| Missing operational team        | `ownership.team.missing` | block prod + notify     | `ownership.team` required |

Runbook (compact):

| Step     | Signal                  | Action                   | Exit criteria     |
| -------- | ----------------------- | ------------------------ | ----------------- |
| Detect   | `lineage.gap.count`     | alert + freeze           | gap closed        |
| Resync   | `catalog.refresh.lag_s` | run catalog sync job     | lag \<= SLA       |
| Repair   | `ownership.drift.count` | reconcile ownership      | drift == 0        |
| Validate | `lineage.coverage_pct`  | replay window + checksum | coverage >= 0.99  |
| Restore  | `data.map.index.lag_s`  | rebuild index + verify   | index lag \<= SLA |

Index rebuild strategy:

| Mode         | Trigger                    | Latency | Cost |
| ------------ | -------------------------- | ------- | ---- |
| Incremental  | hourly sync, small diffs   | low     | low  |
| Full rebuild | schema change, large drift | high    | high |

| Mode         | Risk                 | Use case                  |
| ------------ | -------------------- | ------------------------- |
| Incremental  | missed edges         | default path              |
| Full rebuild | lowest inconsistency | major change or incidents |

Decision rule (minimal):

- If `lineage.gap.count` > 0 or index lag > 2x SLA, run full rebuild.
- Otherwise use incremental rebuild.

Notes:

- Signals are metrics, not metadata keys.
- Ownership sync does not require script content access.

#### Data Map Backfill and Rebuild (Minimal)

> **Goal**: Recover the data map from authoritative logs when gaps occur.

Key takeaways:

- Backfill uses audit + lineage events; no script access required.
- Rebuild is a controlled, time-bounded operation.

| Step     | Input                       | Action                    | Exit criteria     |
| -------- | --------------------------- | ------------------------- | ----------------- |
| Freeze   | `lineage.gap.count` > 0     | pause index refresh       | gap confirmed     |
| Backfill | lineage + audit logs        | replay events for window  | coverage >= 0.99  |
| Rebuild  | catalog snapshot + lineage  | rebuild search index      | index lag \<= SLA |
| Verify   | coverage + freshness checks | compare to SLO thresholds | alerts cleared    |

Notes:

- Prefer incremental backfill; use full rebuild after schema changes or large drift.
