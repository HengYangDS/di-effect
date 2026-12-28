---
subject: di-effect:decision:dolphindb-tiered-auto-cluster
role: decision
state: canonical
decision_id: DR-0094
decision_status: accepted
date: 2026-12-28
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0094: The DolphinDB Automatic Tiered-Storage Check Migrated and Purged Partitions on a Two-Node Cluster

## Context

DR-0085 and DR-0086 did not observe the automatic tiered-storage check in a two-node
DolphinDB 3.00.6 cluster in 80 and 125 minutes after `setRetentionPolicy(db, 960, 0, 168)`.
DR-0090 observed the check run by itself on a single node after the 25-hour probe. The
tiered-storage documentation states that the background worker checks hourly and each
database once a day. The same 25-hour probe ran on a two-node cluster with a local cold
volume, and the cluster observed the check run by itself. (The earlier cluster windows were
too short to include the time of day at which it ran.)

## Decision

**On a two-node DolphinDB 3.00.6 cluster with a local cold volume, after
`setRetentionPolicy(db, 960, 0, 168)` alone, the automatic tiered-storage check migrated the
migration-band partition to the cold volume and, 26 minutes later, purged the
deletion-band partition; both happened without any manual call.**

- **Setup.** Docker `clus24-r3` with 3.00.6 (build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence), started 20:42:03 CST on 2026-12-27 (12:42:03 UTC): controller on
  8900, agent on 8901, data node dnode1 on 8902, the cluster config plus
  `coldVolumes=file:///data/cold` in `cluster.cfg`. TSDB database `dfs://coldclus24`
  partitioned VALUE by trade date 2026.11.01..2026.12.26, table `tick`, three days of
  synthetic ticks of 10,000 rows each: 2026.11.11 (46 days old), 2026.12.15 (12 days old),
  2026.12.25 (2 days old).
- **Policy.** `setRetentionPolicy(db, 960, 0, 168)` at 20:42:29 CST (12:42:29 UTC); the
  probe never called `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- **Check and migration at 22:25:10 UTC on 2026-12-27 (06:25:10 CST on 2026-12-28).** The
  dnode1 log reads `<moveHotDataToColdVolume> Database [dfs://coldclus24] check range is :
2026.12.10 : 2026.12.19`, `[moveChunkToColdVolumes] update permission on controller for
chunks [738e7af2-ec5f-6285-e647-bfbe958a7ad5,]`, and the move log line
  "Finished move chunks cross tiered store [[/20261215/gz,]] chunk mode is TABLE". The
  chunk recovery
  log sets chunk 738e7af2-ec5f-6285-e647-bfbe958a7ad5 to newPath
  `//data/cold/CHUNKS/coldclus24/20261215/gz`. The next poll at 06:25:12 CST showed
  `/coldclus24/20261215/gz` READ_ONLY with a recovery task on it, `/data/cold` 197,549 bytes
  (6 before), and 10,000 rows for each of the three dates.
- **Deletion at 22:51:34 UTC (06:51:34 CST).** The dnode1 log shows a replication entry with
  DROP_PARTITION on tid 1032 for dfs://coldclus24, a DROP_PARTITION audit line with
  deletedPartitions=1, and
  `[purgeOldPartitions] 11 now: 2026.12.27T22:51:34.478 succeed, value: 2026.11.07 :
2026.11.16 tableName: tick`, finished in 36 ms. The probe had stopped at the READ_ONLY
  poll, so the deletion is read from the dnode1 log. The container was killed externally
  (exit 137, no shutdown lines) at 03:51:22 UTC; it was restarted at 12:00 CST on 2026-12-28
  and queried at 12:01 CST: rows only for 2026-12-15 and 2026-12-25 (10,000 each), chunks
  only 20261215 (READ_ONLY) and 20261225 (READ_WRITE), `/data/cold` 197,549 bytes
  (chunk.dict 85 bytes, tick_2/0_00000006 197,354 bytes).
- **Scheduled jobs and window.** The dnode1 log holds 2329 lines `Checking scheduled jobs
[0].` from 05:31:06 UTC on 2026-12-27 to 04:02:07 UTC on 2026-12-28 (every 30 seconds);
  hourly `purgeOldPartitions` lines run at :51:34 UTC from 12:51:34 UTC on 2026-12-27. The
  check ran 9 hours 42 minutes 41 seconds after the policy was set. The two bands it used
  match the documented bands: migration range 2026.12.10 : 2026.12.19 is now minus
  hoursToColdVolume minus 10 days to now minus hoursToColdVolume, and deletion range
  2026.11.07 : 2026.11.16 is now minus retentionHours minus 10 days to now minus
  retentionHours.
- **Probe stop.** The probe stopped at the first READ_ONLY poll (06:25:12 CST) and wrote its
  result then; the deletion and the state after it are recorded from the dnode1 log and a
  direct query taken after the container was restarted, not from the probe's own polling.

## Alternatives Rejected

- **Reading the previous cluster negatives as proof the check never runs.** DR-0085 and
  DR-0086 covered 80 and 125 minutes; the cluster observed the check at 22:25 UTC on the
  next day, which those windows did not reach. The earlier results stand for their own
  windows only.
- **Concluding the cadence from this run.** The documentation says hourly checks and each
  database once a day; this run shows one check and one deletion. The cluster ran the check
  at 22:25 UTC and the single node at 13:16 UTC, so the two runs together do not fix an
  hourly slot either.
- **Treating the deletion as part of the manual function.** The deletion ran under
  `purgeOldPartitions` at 22:51 UTC, 26 minutes after the move, and no manual call was made.
- **Substituting the single-node observation for the cluster one.** DR-0090 covers the
  single node only; this run establishes the same two effects on the two-node cluster.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0094, and the passage DR-0094
adds under Evidence and Revisit carries "(Added to by DR-0094.)" with its link; the rest of
DR-0060 stays in force. DR-0079, DR-0080, DR-0081, DR-0083, DR-0084, DR-0085, DR-0086 and
DR-0090 stay in force for their own setups. No requirement, package or behaviour changes.

## Evidence and Revisit

Measured on 2026-12-27 and 2026-12-28 with dolphindb/dolphindb:v3.00.6 in Docker
`clus24-r3` on one host. The script, configuration, server log excerpt and raw results are
in the ignored local evidence directory `build/evidence/dolphindb-cold-volume`:
`probe_cluster_auto_24h.py`, `probe_cluster_auto_24h.out`,
`probe_cluster_auto_24h_results.json`, `probe_cluster_auto_24h_results_post_purge.json` and
`server-log-cluster-auto24h-check-excerpt.txt`. Documentation read: the tiered-storage
tutorial (Auto-Migration Trigger) and the `setRetentionPolicy` page.

Revisit when the check's cadence is measured over more than one run; or with an S3 cold
volume, an HDD cold volume or a second host.
