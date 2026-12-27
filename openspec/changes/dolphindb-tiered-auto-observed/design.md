# Design: DolphinDB Tiered-Storage Automatic Check Observed on a Single Node

## Context

DR-0083 did not observe the automatic tiered-storage check on a single-node DolphinDB 3.00.6
server in 80 minutes after `setRetentionPolicy(db, 960, 0, 168)`, and DR-0085 and DR-0086
did not observe it in a two-node cluster in 80 and 125 minutes. The tiered-storage
documentation states the background worker checks hourly and each database once a day; the
earlier windows did not cover the time of day at which the check ran. This Change records
the observed run on a single node. No requirement, package or behaviour changes.

## Probe design

- Server: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker `cold24-r3` started 2026-12-27 20:42 CST (12:42 UTC),
  host port 8971 mapped to 8848, the image's default `dolphindb.cfg` plus
  `coldVolumes=file:///data/cold`.
- Data: TSDB database `dfs://cold24` partitioned VALUE by trade date 2026.11.01..2026.12.26,
  table `tick`, three days of synthetic ticks, 10,000 rows each: 2026.11.11 (46 days old),
  2026.12.15 (12 days old), 2026.12.25 (2 days old).
- Policy: `setRetentionPolicy(db, 960, 0, 168)` at 20:42:29 CST (12:42:29 UTC), no manual
  trigger. The probe never calls `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- Observation: `probe_auto_24h.py` polls every 60 s `getClusterChunksStatus` permissions,
  `loadTable(...) group by tradeDate` row counts, `getRecoveryTaskStatus`, `/data/cold` size
  and `now()`; it stops when it sees a READ_ONLY chunk, and reads the server log with
  `grep` from the container after the change.

## Measured results

- **Check at 13:16:20 UTC (21:16:20 CST).** The server log reads
  `<moveHotDataToColdVolume> Database [dfs://cold24] check range is : 2026.12.10 : 2026.12.19`,
  `[moveChunkToColdVolumes] update permission on controller for chunks [...]`, and
  `<moveHotDataToColdVolume> Finished move chunks cross tiered store [[/20261215/2,]] chunk
mode is TABLE`. The chunk recovery log sets chunk `/cold24/20261215/2` to newPath
  `//data/cold/CHUNKS/cold24/20261215/2`.
- **First poll after the move (21:16:31 CST).** `/cold24/20261215/2` READ_ONLY, recovery task
  `/cold24/20261215/2`, `/data/cold` 197,539 bytes (was 6), row counts 10,000 for all three
  dates; `/cold24/20261111/2` and `/cold24/20261225/2` still READ_WRITE. The probe stopped on
  this poll and wrote `probe_auto_24h_results.json`.
- **Deletion at 13:30:21 UTC (21:30:21 CST).** The server log shows a new delete transaction 7
  on `/cold24/20261111/2`, `DROP_PARTITION ... deletedPartitions=1`, and
  `[purgeOldPartitions] 1 now: 2026.12.27T13:30:21.144 succeed, value: 2026.11.07 : 2026.11.16
tableName: tick`, finished in 52 ms. A direct query at 13:33 UTC returned rows only for
  2026-12-15 and 2026-12-25 (10,000 each); `getClusterChunksStatus` lists only the 20261215
  (READ_ONLY) and 20261225 (READ_WRITE) chunks; `/data/cold` 197,539 bytes.
- **Scheduled-job lines.** The log holds 109 lines `Checking scheduled jobs [0].` from
  12:41:57 to 13:35:58 UTC, every 30 seconds.
- **Cluster probe.** The same probe on the two-node cluster `clus24-r3` (`dfs://coldclus24`)
  was still polling at 21:35 CST with all three chunks READ_WRITE and no check-range line; its
  result is out of scope for this record.

## Goals / Non-Goals

**Goals.** Record that the automatic tiered-storage check ran without a manual call on a
single-node DolphinDB 3.00.6 server with a local cold volume, migrated the migration-band
partition and deleted the deletion-band partition.

**Non-Goals.** The cluster probe's result; the check's daily cadence beyond the one run
observed; S3 or OSS cold volumes; HDD cold latency; a second host; HA stream write rate;
paid-licence billing.

## Decisions

- Record one new decision record, DR-0090, updating DR-0060 in part, as DR-0083, DR-0085 and
  DR-0086 did for the negative observations.
- The probe stops at the first READ_ONLY chunk; the deletion is recorded from the server log
  and a direct query taken after the probe stopped, not from the probe's own polling.
- Times are stated in CST (the owner's time) with the UTC server-log timestamp beside them.

## Risks / Trade-offs

- One observed run does not establish the check's cadence (hourly or once a day per database);
  the run happened 34 minutes after the policy was set at 13:16 UTC, and the deletion 14
  minutes later.
- The check range 2026.12.10 : 2026.12.19 matches the documented migration band
  `[now − hoursToColdVolume − 10 days, now − hoursToColdVolume)`, and the deletion range
  2026.11.07 : 2026.11.16 matches `[now − retentionHours − 10 days, now − retentionHours)`.
- The cold volume is a local directory on the container disk; the record says nothing about
  S3 or HDD latency.

## Evidence

`build/evidence/dolphindb-cold-volume/probe_auto_24h.py`,
`probe_auto_24h_results.json`, `probe_auto_24h.out` and
`server-log-auto24h-check-excerpt.txt`. Documentation read: the tiered-storage tutorial
(Auto-Migration Trigger) and the `setRetentionPolicy` page.
