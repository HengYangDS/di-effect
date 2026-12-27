---
subject: di-effect:decision:dolphindb-tiered-cluster-check
role: decision
state: canonical
decision_id: DR-0085
decision_status: accepted
date: 2026-12-27
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0085: The DolphinDB Automatic Tiered-Storage Check Not Observed in Cluster Mode in 80 Minutes

## Context

DR-0083 did not observe the automatic tiered-storage check on a single-node DolphinDB 3.00.6
server with a local cold volume for 80 minutes after `setRetentionPolicy(db, 960, 0, 168)`,
and noted that the documentation describes tiered storage as a cluster-mode feature, so the
single-node result leaves the cluster-mode case open. DR-0065 recorded that a cluster of one
agent and three data nodes was refused by the trial licence's `maxNodes` 3. On 2026-12-27 the
owner asked to continue advancing the DR-0060 gate measurements. A two-node cluster (agent
and one data node) plus the controller fits the cap and is measurable on this host.

## Decision

**In a two-node DolphinDB 3.00.6 cluster with a local cold volume, the automatic
tiered-storage check did not migrate or delete either band's partition within 80 minutes after
`setRetentionPolicy`, across an hour boundary; the single-node result of DR-0083 holds in
cluster mode on this setup.**

- **Setup.** Docker `ddb-cluster` with 3.00.6 (build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence), started at 07:29 CST on 2026-12-27: controller
  `localhost:8900:controller8900`, agent `localhost:8901:agent1`, data node
  `localhost:8902:dnode1` started through the controller's `startDataNode`, and `cluster.cfg`
  `coldVolumes=file:///data/cold`. Two cluster nodes, under the reported `maxNodes` 3.
- **Data and policy.** TSDB database `dfs://coldclus` partitioned VALUE by trade date, table
  `tick`, three days of synthetic ticks of 10,000 rows each: 2026.11.11 (45 days old),
  2026.12.11 (15 days old), 2026.12.25 (1 day old). `setRetentionPolicy(db, 960, 0, 168)` at
  07:30:52 CST on the data node; no manual trigger.
- **Observation.** Every 30 s until 08:51 CST (80 minutes, crossing the 08:00 hour boundary):
  all three chunks (/coldclus/20261111/2, /coldclus/20261211/2, /coldclus/20261225/2) stayed
  `READ_WRITE`, no recovery task appeared on the controller, `/data/cold` held 6 bytes, and
  the row count stayed 10,000 for each date.
- **Server log.** 165 lines `Checking scheduled jobs [0].` from 23:29:26 to 00:51:26 UTC in
  the data node log; only the tiered-storage init lines (`coldVolumes` set to `file:///data/cold`,
  `TieredStorageMgmt init successfully.`); no `moveHotDataToColdVolume`, check-range or
  `moveChunkToColdVolumes` line.

## Alternatives Rejected

- **Treating the cluster result as proof that the automatic check never runs.** It was one
  two-node cluster, one container, one disk and 80 minutes; a daily schedule or a longer
  wait is not excluded and is not observed here.
- **Adding a third data node to test the check.** A third data node is the HA stream Raft
  minimum, not a tiered-storage requirement, and the agent plus three data nodes exceeds the
  trial licence's node cap.
- **Treating the single-node result of DR-0083 as the cluster case.** The documentation
  describes tiered storage as a cluster-mode feature; the two modes were measured separately.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0085, and the passage DR-0085
adds under Evidence and Revisit carries "(Added to by DR-0085.)" with its link; the rest of
DR-0060 stays in force. DR-0083 stays in force and this record removes its cluster-mode
boundary. No requirement, package or behaviour changes.

## Evidence and Revisit

Measured on 2026-12-27 on one host with dolphindb/dolphindb:v3.00.6 in Docker `ddb-cluster`
over loopback. The script, poll output, results and server log excerpt are in the ignored
local evidence directory `build/evidence/dolphindb-cold-volume`: `probe_cluster_auto.py`,
`probe_cluster_auto_results.json`, `probe_cluster_auto.out` and
`server-log-cluster-auto-excerpt.txt`. Documentation read: the tiered-storage tutorial
(Auto-Migration Trigger) and the tiered-storage maintenance page (Storage Policy).

Revisit when the automatic check is observed, after a longer wait or a daily schedule; when a
DolphinDB 3.x release changes tiered storage; or when another DR-0060 gate reports.
