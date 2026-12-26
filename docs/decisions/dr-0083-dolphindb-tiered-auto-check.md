---
subject: di-effect:decision:dolphindb-tiered-auto-check
role: decision
state: canonical
decision_id: DR-0083
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0083: The DolphinDB Automatic Tiered-Storage Check Not Observed in 80 Minutes on 3.00.6

## Context

DR-0079 measured DolphinDB 3.00.6 tiered storage on a local cold volume with the manual
`moveHotDataToColdVolume` trigger and left the scheduled hourly check unwaited. DR-0080
recorded the automatic check unmeasured, and DR-0081 measured the S3 cold volume on MinIO over
loopback without observing the automatic check in a 48-minute poll after
`setRetentionPolicy`. The tiered-storage tutorial says the background worker checks once per
hour, searching [now − hoursToColdVolume − 10 days, now − hoursToColdVolume); the
maintenance page says `setRetentionPolicy` migrates data of 10 days in
[now − retentionHours − 10 days, now − retentionHours). On 2026-12-26 the owner asked to
continue advancing the DR-0060 gate measurements. This record states what the background
check did in 80 minutes on a single-node 3.00.6 server with a local cold volume.

## Decision

**On a single-node DolphinDB 3.00.6 server with a local cold volume, the automatic
tiered-storage check did not migrate or delete either band's partition within 80 minutes after
`setRetentionPolicy`, across an hour boundary; the manual `moveHotDataToColdVolume` function
is the only observed migration path.**

- **Setup.** The Docker container `ddb-cold` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) was started at 18:06 CST on 2026-12-26 with `coldVolumes` set to
  the local directory /data/cold in the file scheme, port 8971. The TSDB database
  `dfs://coldauto` is partitioned VALUE by trade date; the table `tick` holds three days of
  synthetic ticks, 10 symbols x 1,000 rows = 10,000 rows each: 2026.11.11 (45 days old),
  2026.12.11 (15 days old) and 2026.12.25 (1 day old).
- **Policy.** `setRetentionPolicy(db, 960, 0, 168)` ran at 18:08:44 CST: retention 40 days,
  hot 7 days. The 15-day-old 2026.12.11 sits in the tutorial's band [now − 17 days,
  now − 7 days); the 45-day-old 2026.11.11 sits in the maintenance page's band
  [now − 50 days, now − 40 days). `moveHotDataToColdVolume` and `moveChunkToColdVolumes` were
  never called.
- **Observation.** Polling every 30 s until 19:29 CST (80 minutes after the policy was set;
  server time 10:08 to 11:29 UTC, crossing the 19:00 local hour boundary): all three
  partition chunks (/coldauto/20261111/2, /coldauto/20261211/2, /coldauto/20261225/2) stayed
  `READ_WRITE`, no recovery task appeared in `getRecoveryTaskStatus`, `/data/cold` held
  6 bytes, and the row count stayed 10,000 for every date.
- **Server log.** 171 lines `Checking scheduled jobs [0].` from 10:06:27 to 11:31:28 UTC; no
  `moveHotDataToColdVolume`, check-range or `moveChunkToColdVolumes` line; the only
  tiered-storage line is `TieredStorageMgmt init successfully.` at 10:06:23 UTC.

## Alternatives Rejected

- **Treating the observation as proof that the automatic check never runs.** It was one
  single-node server for 80 minutes. The documentation describes tiered storage as a
  cluster-mode feature, and the background worker may need a controller or run once a day or
  at another hour; the record states what was not observed, not that it cannot happen.
- **Treating the manual `moveHotDataToColdVolume` run of DR-0079 as the automatic path.** The
  manual function was called directly there; no retention worker was observed.
- **Inferring the band from the policy.** The two documentation pages name different bands,
  so the probe put a partition in each and neither moved.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0083, and the passage DR-0083
adds under Evidence and Revisit carries "(Added to by DR-0083.)" with its link; the rest of
DR-0060 stays in force. DR-0079, DR-0080 and DR-0081 stay in force. No requirement, package
or behaviour changes. For the tiered-storage gate, migration and deletion stand on the manual
function and on `dropPartition`; an operation that relies on `setRetentionPolicy` alone to
move or delete data has no observation yet.

## Evidence and Revisit

Measured on 2026-12-26 on one host with dolphindb/dolphindb:v3.00.6 in Docker `ddb-cold` over
loopback. The script, poll output, results and server log excerpt are in the ignored local
evidence directory `build/evidence/dolphindb-cold-volume`: `probe_auto.py`,
`probe_auto_results.json`, `probe_auto.out` and `server-log-auto-excerpt.txt`. Documentation
read: the tiered-storage tutorial (Auto-Migration Trigger) and the tiered-storage maintenance
page (Storage Policy).

Revisit when the automatic check is observed, in cluster mode or after a longer wait; when a
DolphinDB 3.x release changes tiered storage; or when another DR-0060 gate reports.
