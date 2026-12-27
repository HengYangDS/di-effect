---
subject: di-effect:decision:dolphindb-tiered-auto-observed
role: decision
state: canonical
decision_id: DR-0090
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0090: The DolphinDB Automatic Tiered-Storage Check Migrated and Purged Partitions on a Single Node

## Context

DR-0083 did not observe the automatic tiered-storage check on a single-node DolphinDB 3.00.6
server with a local cold volume in 80 minutes after `setRetentionPolicy(db, 960, 0, 168)`;
DR-0085 and DR-0086 did not observe it in a two-node cluster in 80 and 125 minutes. The
tiered-storage documentation states that the background worker checks hourly and each
database once a day. On 2026-12-27 a 25-hour probe was started on a single node and in a
two-node cluster so that the window covers a daily pass; the single-node probe observed the
check run by itself. (The earlier windows did not include the time of day at which it ran.)

## Decision

**On a single-node DolphinDB 3.00.6 server with a local cold volume, after
`setRetentionPolicy(db, 960, 0, 168)` alone, the automatic tiered-storage check migrated the
migration-band partition to the cold volume and, 14 minutes later, purged the deletion-band
partition; both happened without any manual call.**

- **Setup.** Docker `cold24-r3` with 3.00.6 (build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence), started 20:42 CST on 2026-12-27 (12:42 UTC), host port 8971 to
  8848, the image's default config plus `coldVolumes=file:///data/cold`. TSDB database
  `dfs://cold24` partitioned VALUE by trade date, table `tick`, three days of synthetic
  ticks of 10,000 rows each: 2026.11.11 (46 days old), 2026.12.15 (12 days old),
  2026.12.25 (2 days old).
- **Policy.** `setRetentionPolicy(db, 960, 0, 168)` at 20:42:29 CST (12:42:29 UTC); the
  probe never called `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- **Check and migration at 21:16:20 CST (13:16:20 UTC).** The server log reads
  `<moveHotDataToColdVolume> Database [dfs://cold24] check range is : 2026.12.10 : 2026.12.19`
  and says "Finished move chunks cross tiered store [[/20261215/2,]] chunk mode is TABLE";
  the
  chunk recovery log sets chunk `/cold24/20261215/2` to newPath
  `//data/cold/CHUNKS/cold24/20261215/2`. The next poll at 21:16:31 CST showed
  `/cold24/20261215/2` READ_ONLY with a recovery task on it, `/data/cold` 197,539 bytes (6
  before), and 10,000 rows for each of the three dates.
- **Deletion at 21:30:21 CST (13:30:21 UTC).** The server log shows a new delete transaction 7
  on `/cold24/20261111/2`, a DROP_PARTITION audit line with deletedPartitions=1, and
  `[purgeOldPartitions] 1 now: 2026.12.27T13:30:21.144 succeed, value: 2026.11.07 : 2026.11.16
tableName: tick`, finished in 52 ms. A direct query at 13:33 UTC returned rows only for
  2026-12-15 and 2026-12-25 (10,000 each); the chunk list shows only the 20261215 (READ_ONLY)
  and 20261225 (READ_WRITE) chunks; `/data/cold` 197,539 bytes.
- **Scheduled jobs and window.** The log holds 109 lines `Checking scheduled jobs [0].` from
  12:41:57 to 13:35:58 UTC (every 30 seconds). The check ran 33 minutes 51 seconds after the
  policy was set. The two bands it used match the documented bands: migration range
  2026.12.10 : 2026.12.19 is now minus hoursToColdVolume minus 10 days to now minus
  hoursToColdVolume, and deletion range 2026.11.07 : 2026.11.16 is now minus retentionHours
  minus 10 days to now minus retentionHours.
- **Probe stop.** The probe stopped at the first READ_ONLY poll (21:16:31 CST) and wrote its
  result then; the deletion is recorded from the server log and a direct query taken after
  that, not from the probe's own polling.

## Alternatives Rejected

- **Reading the previous negatives as proof the check never runs.** DR-0083, DR-0085 and
  DR-0086 covered 80, 80 and 125 minutes; the single node observed the check at 13:16 UTC,
  which those windows did not reach. The earlier results stand for their own windows only.
- **Concluding the cadence from one run.** The documentation says hourly checks and each
  database once a day; this run shows one check and one deletion, not whether the worker
  repeats hourly or daily for this database.
- **Treating the deletion as part of the manual function.** The deletion ran under
  `purgeOldPartitions` at 13:30 UTC, 14 minutes after the move, and no manual call was made.
- **Treating the cluster mode as observed.** At 21:35 CST the two-node cluster probe
  (`clus24-r3`, `dfs://coldclus24`) still had all three chunks READ_WRITE and no check-range
  line; its result is left for a separate record.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0090, and the passage DR-0090
adds under Evidence and Revisit carries "(Added to by DR-0090.)" with its link; the rest of
DR-0060 stays in force. DR-0079, DR-0080, DR-0081, DR-0083, DR-0084, DR-0085 and DR-0086
stay in force for their own setups. No requirement, package or behaviour changes.

## Evidence and Revisit

Measured on 2026-12-27 with dolphindb/dolphindb:v3.00.6 in Docker `cold24-r3` on one host.
The script, configuration, server log excerpt and raw results are in the ignored local
evidence directory `build/evidence/dolphindb-cold-volume`: `probe_auto_24h.py`,
`probe_auto_24h_results.json`, `probe_auto_24h.out` and
`server-log-auto24h-check-excerpt.txt`. Documentation read: the tiered-storage tutorial
(Auto-Migration Trigger) and the `setRetentionPolicy` page.

Revisit when the two-node cluster probe reports; when the check's cadence is measured over
more than one run; or with an S3 cold volume, an HDD cold volume or a second host.
