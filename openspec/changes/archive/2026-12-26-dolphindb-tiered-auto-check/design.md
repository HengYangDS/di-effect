# Design: DolphinDB Tiered-Storage Automatic Check Probe

## Context

DR-0079 measured DolphinDB 3.00.6 tiered storage on a local cold volume with the manual
`moveHotDataToColdVolume` trigger and left the scheduled hourly check unwaited. DR-0081
measured the S3 cold volume on MinIO over loopback and its poll covered 48 minutes after
`setRetentionPolicy`, across the 17:00 hour boundary, without observing the automatic check.
The tiered-storage tutorial says the background worker checks once per hour, searching
[now − hoursToColdVolume − 10 days, now − hoursToColdVolume); the maintenance page says
`setRetentionPolicy` migrates data of 10 days in [now − retentionHours − 10 days,
now − retentionHours). This Change records an 80-minute observation on a single-node server
with a local cold volume. No requirement, package or behaviour changes.

## Probe design

- Server: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence), Docker container `ddb-cold`, started 18:06 CST, port 8971 on the
  host, config `coldVolumes` set to the local directory /data/cold in the file scheme.
- Data: TSDB database `dfs://coldauto` partitioned VALUE by trade date 2026.11.01..2026.12.26,
  table `tick` (symbol, time, price, volume, side, seq, tradeDate), sortColumns symbol, time;
  three days of synthetic ticks, 10 symbols x 1,000 rows = 10,000 rows each: 2026.11.11
  (45 days old), 2026.12.11 (15 days old), 2026.12.25 (1 day old).
- Policy: `setRetentionPolicy(db, 960, 0, 168)` at 18:08:44 CST — retention 40 days, hot
  7 days. Under the tutorial band [now − 17 days, now − 7 days) the 15-day-old 2026.12.11 is
  the migration target; under the maintenance-page band [now − 50 days, now − 40 days) the
  45-day-old 2026.11.11 is the migration target. Both were present.
- No manual trigger: `moveHotDataToColdVolume` and `moveChunkToColdVolumes` were never called.
- Observation: every 30 s until 19:29 CST (80 minutes after the policy was set; server time
  10:08 to 11:29 UTC, crossing the 19:00 local hour boundary): chunk permissions from
  `getClusterChunksStatus`, row counts by date, `getRecoveryTaskStatus`, the size of
  `/data/cold`, and the server log.

## Measured results

- All three partition chunks (/coldauto/20261111/2, /coldauto/20261211/2, /coldauto/20261225/2)
  stayed `READ_WRITE` through the last poll; no recovery task appeared; `/data/cold` held
  6 bytes; row counts stayed 10,000 for each date.
- The server log holds 171 lines `Checking scheduled jobs [0].` from 10:06:27 to 11:31:28 UTC
  and no `moveHotDataToColdVolume`, check-range or `moveChunkToColdVolumes` line; the only
  tiered-storage line is `TieredStorageMgmt init successfully.` at 10:06:23 UTC.

## Goals / Non-Goals

**Goals.** Record whether the automatic tiered-storage check migrates or deletes on a
single-node 3.00.6 server with a local cold volume in 80 minutes.

**Non-Goals.** Cluster mode or a longer wait; the semantics of the maintenance-page band
wording; the S3 automatic check (DR-0081); HA stream write rate; paid-licence billing; the
OSS cold volume; a DolphinDB server on a second host; a physical second host or wide-area
network.

## Decisions

- Take 80 minutes as the observation: enough to exceed the documented hourly interval from
  policy set (18:08:44 to 19:29) and to cross a wall-clock hour boundary.
- Put a partition in each of the two documented bands, so the result does not depend on which
  band wording the automatic worker follows.
- Do not call the manual functions, so any change would be the background worker's.

## Risks / Trade-offs

- Single-node mode: the documentation describes tiered storage as a cluster-mode feature, and
  the background worker may run only where a controller exists. The result is stated as not
  observed on this single-node server, not as absent.
- A worker that runs once a day or at another hour would not appear in 80 minutes.

## Evidence

`build/evidence/dolphindb-cold-volume/probe_auto.py`, `probe_auto_results.json`,
`probe_auto.out` and `server-log-auto-excerpt.txt`. Documentation read: the tiered-storage
tutorial (Auto-Migration Trigger) and the tiered-storage maintenance page (Storage Policy).
