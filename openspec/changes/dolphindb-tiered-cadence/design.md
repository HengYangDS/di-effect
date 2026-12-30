# Design: DolphinDB Tiered-Storage Check Observed Across Two Consecutive Days

## Context

DR-0090 and DR-0094 observed one automatic tiered-storage check each after
`setRetentionPolicy(db, 960, 0, 168)` alone, on a single node and on a two-node cluster.
The tiered-storage documentation, as DR-0094 records it, says the background worker checks
hourly and each database once a day. This Change records a probe that watched past two
consecutive checks. No requirement, package or behaviour changes.

## Probe design

- Server: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker `cold24-r4`, port 8972, with
  `coldVolumes=file:///data/cold`.
- Data: TSDB database `dfs://coldcad` partitioned VALUE by DATEHOUR, table `tick`, 649
  hourly partitions from 2026-11-09T00 to 2026-12-29T00, 10 rows each (6,490 rows), 240 in
  the deletion band and 240 in the migration band at the start.
- Policy: `setRetentionPolicy(db, 960, 0, 168)` at 2026-12-29 00:00:56 UTC (08:00:56 CST),
  no manual call to `moveHotDataToColdVolume` or `moveChunkToColdVolumes`.
- Observation: `probe_cadence.py` polls every 60 s and stopped after the first check;
  `watch_cadence_log.py` (read-only) reads the container's server log every 60 s and the
  READ_WRITE / READ_ONLY counts every 15 min into `probe_cadence_watch.out`. A direct query
  and the server log were read after the second check.

## Measured results

- **After the policy:** 651 chunks READ_WRITE, 0 READ_ONLY, 6,490 rows, `/data/cold` 6 bytes.
- **First check, 2026-12-29 22:48:44.383 UTC (2026-12-30 06:48:44 CST), thread 8be.** The
  server log reads `check range is : 2026.12.12T22 : 2026.12.22T21`, `update permission on
controller for chunks` at 22:48:44.4x UTC and `Finished move chunks cross tiered store`
  at 22:48:44.543 UTC with the range's 240 paths. The poll at 22:48:47 UTC: 411 READ_WRITE,
  240 READ_ONLY with 240 recovery tasks, 6,490 rows, `/data/cold` 341,425 bytes.
- **Deletion, 2026-12-29 22:55:11 UTC.** `DROP_PARTITION tid 28` with `deletedPartitions=218`
  (the partitions in range 2026.11.09T22 : 2026.11.19T21 that existed), 412 ms. Afterwards
  193 READ_WRITE, 240 READ_ONLY, 4,310 rows (218 partitions × 10 rows gone).
- **Second check, 2026-12-30 22:27:04.158 UTC (2026-12-31 06:27:04 CST), thread fcfe.** The
  check range was `2026.12.13T22 : 2026.12.23T21`; `update permission on controller` at
  22:27:04.193 UTC and `Finished move chunks` at 22:27:04.194 UTC. The poll at 22:29 CST and
  the direct query at 22:54 UTC: 169 READ_WRITE, 264 READ_ONLY, 4,310 rows, `/data/cold`
  375,564 bytes. It moved 24 partitions, the new day the range added (12.22T22..12.23T21);
  the log line lists all 240 paths of the range, not only the moved ones.
- **Interval and restart.** The two checks on the rebuilt database are 23 h 38 min 19.8 s
  apart. The server logged `Received signal 15` at 2026-12-30 17:54:11 UTC and
  `[startup::initScheduleJobs]` at 17:54:16 UTC; the process restarted inside the running
  container. The run-1 database's check at 2026-12-28 22:48:43.653 UTC and the rebuilt
  database's first check are 24 h 00 min 00.7 s apart.
- **Hourly purge.** `purgeOldPartitions` ran at :55:11 UTC each hour before the restart
  (lines 43–59 on 12-30) and at :51:20 UTC after it. The 2026-12-30 22:51:20 UTC run took
  range 2026.11.10T22 : 2026.11.20T21 and reported "None of the specified partitions exist".

## Goals / Non-Goals

**Goals.** Record that the automatic move check ran once about every 24 hours and moved in
one batch each partition that had become due, and that `purgeOldPartitions` ran hourly.

**Non-Goals.** Whether the check time of day is fixed when no restart intervenes beyond the
two checks seen; S3 or OSS cold volumes; HDD cold latency; a two-node cluster; partitions
older than the purge range's start.

## Decisions

- Record one new decision record, DR-0096, updating DR-0060 in part.
- State the interval and the restart together: the 23 h 38 min gap followed a server restart,
  so the record does not claim a fixed daily slot.

## Risks / Trade-offs

- Only two checks on the rebuilt database: the daily cadence rests on those two and the
  exact 24 h gap of the run-1 check pair. A third check without a restart would confirm it.

## Verification

- `openspec validate --all --strict --json`, `ethos lane format --check` and the repository's
  documentation checks pass on the changed files.
