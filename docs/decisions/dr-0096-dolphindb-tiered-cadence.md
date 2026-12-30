---
subject: di-effect:decision:dolphindb-tiered-cadence
role: decision
state: canonical
decision_id: DR-0096
decision_status: accepted
date: 2026-12-31
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0096: The DolphinDB Automatic Tiered-Storage Check Ran Once a Day and Moved Each Day's Newly Due Partitions in One Batch

## Context

DR-0090 and DR-0094 each observed one automatic tiered-storage check after
`setRetentionPolicy(db, 960, 0, 168)` alone, on a single node and on a two-node cluster. The
tiered-storage documentation, as DR-0094 records it, says the background worker checks
hourly and each database once a day. One check in a short window could not show how often
the check runs, how many partitions one check moves, or whether the purge runs on the same
schedule. A single-node probe with 649 hourly partitions watched two consecutive automatic
checks.

## Decision

**On a single-node DolphinDB 3.00.6 server with a local cold volume, after
`setRetentionPolicy(db, 960, 0, 168)` alone, the automatic move check ran about once every
24 hours and moved in one batch the partitions that had become due since the previous
check; the separate `purgeOldPartitions` job ran hourly.**

- **Setup.** Docker `cold24-r4` with 3.00.6 (build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence), host port 8972, `coldVolumes=file:///data/cold`. TSDB database
  `dfs://coldcad` partitioned VALUE by DATEHOUR, table `tick`: 649 hourly partitions from
  2026-11-09T00 to 2026-12-29T00, 10 rows each (6,490 rows); at the start 240 partitions
  were in the deletion band and 240 in the migration band. `setRetentionPolicy(db, 960, 0, 168)`
  at 2026-12-29 00:00:56 UTC (08:00:56 CST); after it 651 chunks were READ_WRITE, none
  READ_ONLY, `/data/cold` held 6 bytes, and the probe never called
  `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- **First check, 22:48:44.383 UTC on 2026-12-29 (06:48:44 CST on 12-30), thread 8be.** The
  server log reads `<moveHotDataToColdVolume> Database [dfs://coldcad] check range is : 2026.12.12T22 : 2026.12.22T21`, `[moveChunkToColdVolumes] update permission on
controller for chunks` at 22:48:44.4x UTC, and `2026-12-29 22:48:44.543804000,8be <INFO> :<moveHotDataToColdVolume> Finished move chunks cross tiered store [[/20261212T22/p,]] chunk mode is TABLE`
  at 22:48:44.543 UTC with the range's 240 paths. The next poll at 22:48:47 UTC: 411
  READ_WRITE, 240 READ_ONLY with 240 recovery tasks, 6,490 rows, `/data/cold` 341,425 bytes.
  The check moved the migration band's 240 partitions in one batch.
- **Deletion, 22:55:11 UTC on 2026-12-29.** `purgeOldPartitions` dropped 218 partitions in
  range `2026.11.09T22 : 2026.11.19T21` (`8be <INFO> :replicationInfo mode 0 op DROP_PARTITION tid 28 dbName dfs://coldcad`,
  `deletedPartitions=218`; completed in 412 ms). Afterwards 193 READ_WRITE, 240 READ_ONLY,
  4,310 rows.
- **Second check, 22:27:04.158 UTC on 2026-12-30 (06:27:04 CST on 12-31), thread fcfe.** The
  check range was
  `<moveHotDataToColdVolume> Database [dfs://coldcad] check range is : 2026.12.13T22 : 2026.12.23T21`; `[moveChunkToColdVolumes] update permission on controller` at
  22:27:04.193 UTC and `2026-12-30 22:27:04.194370000,fcfe <INFO> :<moveHotDataToColdVolume> Finished move chunks cross tiered store [[/20261213T22/p,]] chunk mode is TABLE` at 22:27:04.194 UTC. The direct query at
  22:54 UTC: 169 READ_WRITE, 264 READ_ONLY, 4,310 rows, `/data/cold` 375,564 bytes. It moved
  24 partitions, the new day the range gained over the previous 12.12T22 : 12.22T21 (the
  range's newest day, 12.22T22..12.23T21); the log line lists all 240 paths of the range.
- **Interval and restart.** The two checks on the rebuilt database are 23 h 38 min 19.8 s
  apart, not 24 h. The server logged `1b15 <WARNING> :Received signal 15` at 17:54:11 UTC on 2026-12-30 and
  `[startup::initScheduleJobs]` at 17:54:16 UTC; the process restarted inside the running
  container. The run-1 database's check at 22:48:43.653 UTC on 2026-12-28 and the rebuilt
  database's first check are 24 h 00 min 00.7 s apart.
- **Hourly purge job.** `purgeOldPartitions` ran at :55:11 UTC each hour before the restart
  (runs 43–59 on 12-30) and at :51:20 UTC after it. The 22:51:20 UTC run on 2026-12-30 took
  range `2026.11.10T22 : 2026.11.20T21` and reported "None of the specified partitions exist",
  because the 12-29 22:55:11 UTC run had already dropped them.

## Alternatives Rejected

- **Concluding an hourly check from the documentation's "checks hourly".** Across 24 hours
  the database logged one check, and the move came all at once: 240 partitions in one second
  on the first day and 24 on the second.
- **Taking 22:48 UTC as a fixed daily slot.** The third check came at 22:27 UTC, after the
  server restarted at 17:54 UTC; the slot is not fixed across a restart.
- **Treating `purgeOldPartitions` as part of the daily check.** It ran every hour at :55:11
  UTC, then at :51:20 UTC after the restart, and its deletion at 22:55:11 UTC came six
  minutes after the move check.
- **Reading the 24 moved partitions from the finish log line.** That line lists all 240 paths
  of the check range; the moved count is the READ_WRITE to READ_ONLY change (193 to 169 and
  240 to 264).

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0096, and the passage DR-0096
adds under Evidence and Revisit carries "(Added to by DR-0096.)" with its link; the rest of
DR-0060 stays in force. DR-0079, DR-0080, DR-0081, DR-0083, DR-0084, DR-0085, DR-0086,
DR-0090 and DR-0094 stay in force for their own setups. No requirement, package or behaviour
changes.

## Evidence and Revisit

Measured on 2026-12-29 and 2026-12-30 with dolphindb/dolphindb:v3.00.6 in Docker
`cold24-r4` on one host. The script, watcher, server log excerpt and raw results are in the
ignored local evidence directory `build/evidence/dolphindb-cold-volume`: `probe_cadence.py`,
`probe_cadence_results.json`, `watch_cadence_log.py`, `probe_cadence_watch.out`,
`probe_cadence_results_second_check.json` and `server-log-cadence-excerpt.txt`.
Documentation read: the tiered-storage tutorial (Auto-Migration Trigger) as DR-0094
records it; no documentation page was read again for this run.

Revisit when three or more checks run without a server restart; or with an S3 cold volume,
an HDD cold volume, a two-node cluster, or partitions older than the purge range's start.
