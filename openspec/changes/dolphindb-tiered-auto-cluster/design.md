# Design: DolphinDB Tiered-Storage Automatic Check Observed on a Two-Node Cluster

## Context

DR-0085 and DR-0086 did not observe the automatic tiered-storage check in a two-node
DolphinDB 3.00.6 cluster in 80 and 125 minutes after `setRetentionPolicy(db, 960, 0, 168)`.
DR-0090 observed it on a single node with the same policy in a 25-hour probe. The
tiered-storage documentation states the background worker checks hourly and each database
once a day; the earlier windows did not cover the time of day at which the check ran. This
Change records the observed run on the two-node cluster. No requirement, package or
behaviour changes.

## Probe design

- Server: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker `clus24-r3`: controller on 8900, agent on 8901, data
  node dnode1 on 8902, started 2026-12-27 20:42:03 CST (12:42:03 UTC), with the cluster
  config plus `coldVolumes=file:///data/cold` in `cluster.cfg`.
- Data: TSDB database `dfs://coldclus24` partitioned VALUE by trade date 2026.11.01..2026.12.26,
  table `tick`, three days of synthetic ticks, 10,000 rows each: 2026.11.11 (46 days old),
  2026.12.15 (12 days old), 2026.12.25 (2 days old). The chunk paths end in `/gz`.
- Policy: `setRetentionPolicy(db, 960, 0, 168)` at 20:42:29 CST (12:42:29 UTC), no manual
  trigger. The probe never calls `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- Observation: `probe_cluster_auto_24h.py` polls every 60 s, through the controller,
  `getClusterChunksStatus` permissions, `getRecoveryTaskStatus`, `loadTable(...) group by
tradeDate` row counts on dnode1, `/data/cold` size and `now()`; it stops when it sees a
  READ_ONLY chunk, and reads the dnode1 log with `grep` from the container after the change.

## Measured results

- **Check at 22:25:10 UTC on 2026-12-27 (06:25:10 CST on 2026-12-28).** The dnode1 log
  reads `<moveHotDataToColdVolume> Database [dfs://coldclus24] check range is : 2026.12.10 : 2026.12.19`,
  `[moveChunkToColdVolumes] update permission on controller for chunks [738e7af2-ec5f-6285-e647-bfbe958a7ad5,]`,
  and `<moveHotDataToColdVolume> Finished move chunks cross tiered store [[/20261215/gz,]] chunk mode is TABLE`.
  The chunk recovery log sets chunk 738e7af2-ec5f-6285-e647-bfbe958a7ad5 to newPath
  `//data/cold/CHUNKS/coldclus24/20261215/gz`.
- **First poll after the move (06:25:12 CST).** `/coldclus24/20261215/gz` READ_ONLY with a
  recovery task on it, `/data/cold` 197,549 bytes (6 before), row counts 10,000 for all three
  dates; `/coldclus24/20261111/gz` and `/coldclus24/20261225/gz` still READ_WRITE. The probe
  stopped on this poll and wrote `probe_cluster_auto_24h_results.json`.
- **Deletion at 22:51:34 UTC (06:51:34 CST).** The dnode1 log shows a replication entry
  `op DROP_PARTITION tid 1032 dbName dfs://coldclus24`, a `DROP_PARTITION` audit line with
  `deletedPartitions=1`, and
  `[purgeOldPartitions] 11 now: 2026.12.27T22:51:34.478 succeed, value: 2026.11.07 : 2026.11.16 tableName: tick`,
  finished in 36 ms. The probe had stopped at the READ_ONLY poll, so the deletion is read
  from the log. The container was killed externally (exit 137, no shutdown lines) at 03:51:22
  UTC; restarted at 12:00 CST on 2026-12-28 and queried at 12:01 CST: rows only for
  2026-12-15 and 2026-12-25 (10,000 each), `getClusterChunksStatus` only the 20261215
  (READ_ONLY) and 20261225 (READ_WRITE) chunks, `/data/cold` 197,549 bytes (chunk.dict 85
  bytes, tick_2/0_00000006 197,354 bytes). Saved as
  `probe_cluster_auto_24h_results_post_purge.json`.
- **Scheduled-job lines.** The dnode1 log holds 2329 lines `Checking scheduled jobs [0].`
  from 05:31:06 UTC on 2026-12-27 to 04:02:07 UTC on 2026-12-28 (every 30 seconds); hourly
  `purgeOldPartitions` lines run at :51:34 UTC from 12:51:34 UTC on 2026-12-27. The check ran
  9 hours 42 minutes 41 seconds after the policy was set. The two bands it used match the
  documented bands: migration range 2026.12.10 : 2026.12.19, deletion range 2026.11.07 :
  2026.11.16.

## Goals / Non-Goals

**Goals.** Record that the automatic tiered-storage check ran without a manual call on a
two-node DolphinDB 3.00.6 cluster with a local cold volume, migrated the migration-band
partition and deleted the deletion-band partition.

**Non-Goals.** The check's daily cadence beyond the one run observed; S3 or OSS cold volumes;
HDD cold latency; a second host; HA stream write rate; paid-licence billing.

## Decisions

- Record one new decision record, DR-0094, updating DR-0060 in part, as DR-0090 did for the
  single-node observation.
- The probe stops at the first READ_ONLY chunk; the deletion and the post-deletion state are
  recorded from the dnode1 log and a direct query taken after the container was restarted,
  not from the probe's own polling.
- Times are stated in CST (the owner's time) with the UTC server-log timestamp beside them.

## Risks / Trade-offs

- One observed run on this cluster does not establish the check's cadence; the check ran at
  22:25:10 UTC, about 9.7 hours after the policy was set, and the deletion 26 minutes later.
- The cluster's check ran at a different time of day from the single-node run (22:25 UTC
  against 13:16 UTC), so the two runs together do not fix an hourly slot either.
- The cold volume is a local directory on the container disk; the record says nothing about
  S3 or HDD latency.
- The container was killed externally after the observed events; the post-purge query relies
  on the persisted data directory surviving the restart, which it did.

## Evidence

`build/evidence/dolphindb-cold-volume/probe_cluster_auto_24h.py`,
`probe_cluster_auto_24h.out`, `probe_cluster_auto_24h_results.json`,
`probe_cluster_auto_24h_results_post_purge.json` and
`server-log-cluster-auto24h-check-excerpt.txt`. Documentation read: the tiered-storage
tutorial (Auto-Migration Trigger) and the `setRetentionPolicy` page.
