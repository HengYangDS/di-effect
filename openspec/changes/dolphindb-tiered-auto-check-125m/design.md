# Design: 125-Minute Cluster Run of the DolphinDB Automatic Tiered-Storage Check

## Context

DR-0085 recorded an 80-minute cluster observation of the automatic tiered-storage check on
DolphinDB 3.00.6. This Change records the longer run of a second lane with the same setup. No
requirement, package or behaviour changes.

## Probe design

- DolphinDB: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker container `ddb-coldcluster`: controller 8900
  (controller8900), agent 8901 (agent1) and data node dnode1 8902, ports mapped to 18920,
  18921 and 18922. The data node ran with `coldVolumes=file:///data/cold` from `cluster.cfg`.
- Data: TSDB database `dfs://coldauto` partitioned VALUE by tradeDate, table `tick`, three
  dates of 10,000 rows each: 2026.11.11 (45 days old), 2026.12.11 (15 days old) and 2026.12.25
  (1 day old). The probe connected to the data node for DFS operations and to the controller
  for cluster status.
- Policy: `setRetentionPolicy(database('dfs://coldauto'), 960, 0, 168)` at 2026-12-26
  23:28:54 UTC; `schema` showed retentionHours 960, hoursToColdVolume 168 and
  retentionDimension 0. The manual functions were never called.
- Observation: every 30 s until 2026-12-27 01:34:08 UTC (125 minutes, crossing the UTC 00:00
  and 01:00 boundaries; 250 polls): chunk permissions from `getClusterChunksStatus` on the
  controller, row counts, `getRecoveryTaskStatus`, `du -sb /data/cold`, and `getScheduledJobs()`
  on the controller and on dnode1 before, after setting the policy and at the end.

## Measured results

- All three partition chunks stayed READ_WRITE in all 250 polls; the row count stayed 10,000
  for every date; no coldauto task appeared; `/data/cold` held 6 bytes before and after.
- `getScheduledJobs()` returned an empty table on the controller and on dnode1 before, after
  setting the policy and at the end.
- controller.log and dnode1.log each held 257 lines `Checking scheduled jobs [0].` from
  23:26:24 to 01:34:28 UTC; no moveHotDataToColdVolume, check-range or moveChunkToColdVolumes
  line appeared.

## Goals / Non-Goals

- Goal: extend the cluster observation across two hour boundaries and record the scheduled-job
  list.
- Non-goal: a wait past a daily boundary; an S3 cold volume; a second host.

## Decisions

- Keep the same setup as DR-0085 so the two cluster runs are directly comparable.
- Record the run as its own DR because DR-0085 was already accepted.

## Risks / Trade-offs

- 125 minutes covers two UTC hour boundaries, not a full day.
- One data node and a local cold volume on one host do not show a multi-node cluster or an S3
  cold volume.

## Verification

- `cluster_probe.py` wrote `cluster_probe_results.json` and `cluster_probe.out`; `config/`,
  `controller.log`, `dnode1.log` and `agent.log` are kept beside them.
- `openspec validate --all --strict --json`, `ethos lane format --check` and the repository's
  documentation checks pass on the changed files.
