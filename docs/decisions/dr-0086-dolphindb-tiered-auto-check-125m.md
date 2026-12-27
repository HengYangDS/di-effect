---
subject: di-effect:decision:dolphindb-tiered-auto-check-125m
role: decision
state: canonical
decision_id: DR-0086
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0086: The DolphinDB Automatic Tiered-Storage Check Still Not Observed in 125 Minutes Across Two Hour Boundaries in Cluster Mode

## Context

DR-0083 watched the automatic tiered-storage check for 80 minutes on a single-node DolphinDB
3.00.6 server with a local cold volume and saw nothing. DR-0085 recorded the same result for
80 minutes on a two-node cluster with a local cold volume. On 2026-12-27 two lanes ran the
cluster probe at the same time; the lane that landed DR-0085 stopped at 80 minutes and this
record adds the other lane's longer run, which crossed two UTC hour boundaries and also
read the scheduled-job list on the controller and on the data node. This record is DR-0086
because DR-0085 was already accepted.

## Decision

**On a DolphinDB 3.00.6 cluster with one controller, one agent and one data node and a local
cold volume, the automatic tiered-storage check did not migrate or delete either band's
partition within 125 minutes after `setRetentionPolicy`, across two UTC hour boundaries, and
no scheduled job was visible on the controller or the data node; the manual
`moveHotDataToColdVolume` function remains the only observed migration path.**

- **Setup.** The Docker container `ddb-coldcluster` (3.00.6, build 2026.07.07, LINUX_ABI
  ARM64, community/trial licence) ran controller 8900 (controller8900), agent 8901 (agent1)
  and data node dnode1 8902 (ports mapped to 18920, 18921, 18922). The data node started at
  23:26:26 UTC on 2026-12-26 with `coldVolumes=file:///data/cold` from `cluster.cfg` and its
  log recorded the tiered-storage manager initialising on that local directory. The TSDB
  database `dfs://coldauto` is partitioned VALUE by trade date; the table `tick` holds three
  days of synthetic ticks, 10 symbols x 1,000 rows = 10,000 rows each: 2026.11.11 (45 days
  old), 2026.12.11 (15 days old) and 2026.12.25 (1 day old).
- **Policy.** `setRetentionPolicy(database('dfs://coldauto'), 960, 0, 168)` ran on the data
  node at 2026-12-26 23:28:54 UTC (07:28:54 CST on 2026-12-27), and `schema` showed
  retentionHours 960, hoursToColdVolume 168 and retentionDimension 0. The 15-day-old
  2026.12.11 sits in the migration band [now - 17 days, now - 7 days), and the 45-day-old
  2026.11.11 sits in the deletion band [now - 50 days, now - 40 days). The probe never
  called `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- **Observation.** Polling every 30 s from the controller and the data node until 2026-12-27
  01:34:08 UTC (09:34:08 CST; 125 minutes after the policy was set, crossing the UTC 00:00
  and 01:00 boundaries; 250 polls): all three partition chunks (/coldauto/20261111/g,
  /coldauto/20261211/g, /coldauto/20261225/g) stayed `READ_WRITE`, the row count stayed
  10,000 for every date, no coldauto task appeared in `getRecoveryTaskStatus`, and the cold
  directory held 6 bytes before and after. No poll differed from the first.
- **Scheduled jobs and logs.** `getScheduledJobs()` on the controller and on dnode1 returned
  an empty table before setting the policy, right after it and at the end. controller.log and
  dnode1.log each held 257 lines "Checking scheduled jobs [0]." from 23:26:24 to 01:34:28
  UTC; no `moveHotDataToColdVolume`, check-range or `moveChunkToColdVolumes` line appeared,
  and the only tiered-storage lines were the data node's start-up lines.

## Alternatives Rejected

- **Treating the empty `getScheduledJobs()` as proof that no worker exists.** The background
  worker may be internal to the server and not a user scheduled job; the empty table only
  shows that setting the retention policy registered no scheduled job visible to the
  function.
- **Treating the result as proof that the automatic check never runs.** It was one cluster on
  one host with a local cold volume for 125 minutes; a check that runs once a day or at a
  fixed hour would not appear in this window, and neither DR-0083 nor DR-0085 nor this run
  covers a full day.
- **Treating this run as a separate setup from DR-0085.** The setup matches DR-0085 (same
  image, same three processes, same policy, same bands, same dates) except for the database
  name and the longer window; the two runs agree.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0086, and the passage DR-0086
adds under Evidence and Revisit carries "(Added to by DR-0086.)" with its link; the rest of
DR-0060 stays in force. DR-0079, DR-0080, DR-0081, DR-0083, DR-0084 and DR-0085 stay in
force. No requirement, package or behaviour changes. For the tiered-storage gate, migration
and deletion stand on the manual function and on `dropPartition`; an operation that relies
on `setRetentionPolicy` alone to move or delete data has no observation yet.

## Evidence and Revisit

Measured on 2026-12-26 and 2026-12-27 with dolphindb/dolphindb:v3.00.6 in Docker
`ddb-coldcluster` on one host. The script, configuration, server logs and raw results are in
the ignored local evidence directory `build/evidence/dolphindb-tiered-auto-cluster`:
`cluster_probe.py`, `cluster_probe_results.json`, `cluster_probe.out`, `config/`,
`controller.log`, `dnode1.log` and `agent.log`. Documentation read: the tiered-storage
tutorial (Data Migration Process) and the `setRetentionPolicy` page.

Revisit when the automatic check is observed, after a wait past a daily boundary, or with an
S3 cold volume in cluster mode; when a DolphinDB 3.x release changes tiered storage; or when
another DR-0060 gate reports.
