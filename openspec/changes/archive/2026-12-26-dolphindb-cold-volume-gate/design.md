# Design: DolphinDB Cold Volume (Tiered Storage) Gate Probe

## Context

DR-0078 adopted tiered storage: `setRetentionPolicy(db, retentionHours, retentionDimension,
hoursToColdVolume)` keeps the last `hoursToColdVolume` in volumes, migrates the band
[now − hoursToColdVolume − 10 days, now − hoursToColdVolume) to `coldVolumes`, and deletes the
band [now − retentionHours − 10 days, now − retentionHours); the background check runs hourly
and each database once a day; cold data is in DolphinDB's own format and read-only after
migration. DR-0078 left the cold-volume read latency and the OSS cold volume unmeasured. This
Change records a probe of the mechanism on DolphinDB 3.00.6 community edition over loopback.
No requirement, package or behaviour changes.

## Probe design

- Server: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker container `ddb-cold`, port 8971 on the host, config
  `coldVolumes` set to the local directory /data/cold in the file scheme. A bare path without
  the scheme prefix crashed the server at startup (exit 139); the binary states the format as a
  local directory written in the file scheme with an absolute path, or an S3 directory in the
  s3 scheme.
- Data: TSDB database `dfs://coldprobe` partitioned VALUE by trade date 2026.11.01..2026.12.26,
  table `tick` (symbol, time, price, volume, side, seq, tradeDate), sortColumns symbol, time;
  five days of synthetic ticks, 20 symbols × 50,000 rows = 1,000,000 rows each:
  2026.11.11 (45 days old), 2026.11.21 (35 days), 2026.12.11 (15 days), 2026.12.21 (5 days),
  2026.12.25 (1 day).
- Policy: `setRetentionPolicy(db, 960, 0, 168)` — retention 40 days, hot 7 days. Migration band
  [now − 17 days, now − 7 days) = 2026.12.09..2026.12.18, which holds 2026.12.11; deletion band
  [now − 50 days, now − 40 days) = 2026.11.06..2026.11.16, which holds 2026.11.11.
- Migration trigger: `moveHotDataToColdVolume()` rather than the hourly background check.
- Measurements: bytes of the database directory under `storage/CHUNKS/coldprobe` and of
  `/data/cold`; row counts by date; append and delete on the migrated partition; query latency
  as median of 7 runs after `clearAllCache()`.

## Measured results

- `setRetentionPolicy(db, 300, 0, 168)` was refused: "RetentionHour must be 7*24 hours more
  than hoursToColdVolume." `setRetentionPolicy(db, 900, 0, 168)` was accepted even though the
  documentation says the interval must be divisible by the partition granularity (900 and 168
  are not multiples of 24); whether an indivisible value is actually honoured was not followed.
  `setRetentionPolicy(db, 960, 0, 168)` was accepted.
- `moveHotDataToColdVolume()` logged check range `2026.12.09 : 2026.12.18`, moved the chunk
  `339ed666-913f-f38b-4145-e7a8b1fbf93a` (`/20261211/2`) to
  `//data/cold/CHUNKS/coldprobe/20261211/2`; hot storage fell from 90,036,540 to 72,026,723
  bytes and `/data/cold` grew to 18,010,467 bytes. No other date moved.
- Row counts stayed 1,000,000 for every date before and after. The migrated partition was
  readable afterwards (1,000,000 rows).
- Append to the migrated partition was refused: `Failed to append into a DFS table: openChunks
failed on ...`; delete was refused: `openChunks failed on '/coldprobe/20261211/2', chunk ...
is not allowed to write: No such file or directory`. Both failed as read-only.
- Latency, median of 7 runs after `clearAllCache()`, in ms: range query one symbol one hour
  hot before 2.09 and after 1.75; the to-be-cold partition before migration 2.05 and after
  1.88; full-day scan grouped by symbol before 0.99 and after 1.02. The cold volume is a local
  directory on the same disk as the hot volume and the OS page cache was warm, so the figure
  shows no penalty on this setup and does not measure an HDD or S3 cold volume.
- The 45-day-old 2026.11.11 partition, inside the documented deletion band, was not deleted by
  `moveHotDataToColdVolume()`; its count stayed 1,000,000. The hourly scheduled check that the
  documentation says performs deletion was not waited for.

## Goals / Non-Goals

**Goals.** Record the measured cold-volume behaviour: policy, migration, read-only, latency,
and the two points that differed from the documentation.

**Non-Goals.** The OSS cold volume; cold-volume latency on an HDD or S3; the scheduled deletion
check; HA stream write rate; paid-licence billing; a DolphinDB server on a second host; a
physical second host or wide-area network; a change to DR-0078's strategy.

## Evidence

`build/evidence/dolphindb-cold-volume/probe_cold.py`, `probe_cold_results.json` and the server
log excerpt `server-log-excerpt.txt`, kept in the ignored local evidence directory. The
container and its scratch directory were removed after the run.

## Decisions

- Record the probe results in DR-0079, which updates DR-0060; the strategy of DR-0078 stands
  unchanged.
- Keep the probe data and results in the ignored local evidence directory only; no tracked
  change beyond the decision record and the index.

## Risks / Trade-offs

- The cold volume is a local directory on the same SSD as the hot volume and the OS page cache
  was warm, so the measured latency does not stand for an HDD or S3 cold volume.
- The hourly scheduled retention check was not waited for, so the deletion band result is only
  what `moveHotDataToColdVolume()` did within the probe.
- The acceptance of an indivisible `setRetentionPolicy` interval (900 against 168) was observed
  once and its later effect was not followed.
