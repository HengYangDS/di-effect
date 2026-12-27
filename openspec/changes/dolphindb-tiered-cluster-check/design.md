# Design: DolphinDB Tiered-Storage Automatic Check in Cluster Mode

## Context

DR-0083 did not observe the automatic tiered-storage check on a single-node DolphinDB 3.00.6
server with a local cold volume for 80 minutes after `setRetentionPolicy(db, 960, 0, 168)`,
and noted the documentation describes tiered storage as a cluster-mode feature. This Change
repeats the observation on a two-node cluster inside the community licence's three-node cap.
No requirement, package or behaviour changes.

## Probe design

- Server: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker `ddb-cluster` started 2026-12-26 23:29 UTC (07:29 CST):
  controller `localhost:8900:controller8900`, agent `localhost:8901:agent1`, data node
  `localhost:8902:dnode1` started through the controller's `startDataNode`, with
  `cluster.cfg` `coldVolumes=file:///data/cold`. Two cluster nodes (agent and data node);
  the licence reported `maxNodes` 3.
- Data: TSDB database `dfs://coldclus` partitioned VALUE by trade date 2026.11.01..2026.12.26,
  table `tick`, three days of synthetic ticks, 10,000 rows each: 2026.11.11 (45 days old),
  2026.12.11 (15 days old), 2026.12.25 (1 day old).
- Policy: `setRetentionPolicy(db, 960, 0, 168)` at 07:30:52 CST on the data node, no manual
  trigger.
- Observation: every 30 s until 08:51 CST (80 minutes, crossing the 08:00 hour boundary):
  `getClusterChunksStatus` and `getRecoveryTaskStatus` on the controller, row counts and
  `now()` on the data node, `/data/cold` size and the data node log in the container.

## Measured results

- All three chunks (/coldclus/20261111/2, /coldclus/20261211/2, /coldclus/20261225/2) stayed
  `READ_WRITE` through the last poll (08:51:03); no recovery task appeared; `/data/cold` held
  6 bytes; row counts stayed 10,000 for each date.
- The data node log holds 165 lines `Checking scheduled jobs [0].` from 23:29:26 to 00:51:26
  UTC and only the tiered-storage init lines (`coldVolumes = file:///data/cold`,
  `TieredStorageMgmt init successfully.`); no `moveHotDataToColdVolume`, check-range or
  `moveChunkToColdVolumes` line.

## Goals / Non-Goals

**Goals.** Record whether the automatic tiered-storage check migrates or deletes in a
two-node cluster on a local cold volume in 80 minutes.

**Non-Goals.** A longer wait or a daily schedule; a third data node (needed for Raft HA stream,
not for tiered storage); S3 or OSS cold volumes; HDD cold latency; a second host; HA stream
write rate; paid-licence billing.

## Decisions

- Two cluster nodes (agent and data node) plus the controller, under the licence's
  `maxNodes` 3; the earlier attempt in DR-0065 refused four nodes (agent plus three data
  nodes).
- One data node is enough to exercise tiered storage; more data nodes would not change the
  single-node replica path observed here.
- The same three dates and policy as DR-0083, to compare the two modes directly.

## Risks / Trade-offs

- 80 minutes covers the documented hourly interval and one hour boundary, not a daily
  schedule.
- The controller and data node share one Docker container and one disk; the result is about
  the background worker, not about storage latency.

## Evidence

`build/evidence/dolphindb-cold-volume/probe_cluster_auto.py`,
`probe_cluster_auto_results.json`, `probe_cluster_auto.out` and
`server-log-cluster-auto-excerpt.txt`. Documentation read: the tiered-storage tutorial
(Auto-Migration Trigger) and the tiered-storage maintenance page (Storage Policy).
