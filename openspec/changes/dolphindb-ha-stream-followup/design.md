# Design: DolphinDB HA Stream Table Mechanism and the Remaining Unproven Items

## Context

The owner asked on 2026-12-26 (12:12 CST) what still waited for confirmation and asked to dig
deeper into DolphinDB's unproven items and mechanisms. DR-0078 recorded the storage and query
strategy, the HA stream requirement and tiered storage, and left the HA stream write rate,
the OSS cold volume, the DolphinDB server on a second host and a physical second host or
wide-area network unmeasured. This Change reads the DolphinDB 3.00.6 official documentation
for the HA stream mechanism, tiered storage, the AWS plugin and function configuration, and
runs a second probe on DolphinDB 3.00.6 community edition: a single-machine cluster (one
controller, one agent, one data node) in a Docker container over loopback with 2 CPUs, where
the licence reported a maximum of 3 nodes. DR-0080 records the findings; no requirement,
package or behaviour changes.

The probe created the OLAP database `dfs://tier`, partitioned by VALUE on the trade date over
40 days (2026-11-16 to 2026-12-25), with 100,000 synthetic rows a day (4,000,000 rows),
columns cdate, symbol, val and qty. It called `setRetentionPolicy(db, 720, 0, 120)` and
`moveHotDataToColdVolume(1000)`, polled `getRecoveryTaskStatus` and `getClusterChunksStatus`
through the controller, and timed a one-day sum on a hot and a cold partition after
`clearAllCache()` (median of five runs). The script, configuration and results are in
`build/evidence/dolphindb-tiered/`: `tiered_probe.py` and `tiered_results.json`.

## Goals / Non-Goals

**Goals.** Record the HA stream table mechanism and DolphinDB's own write benchmark; the OSS
cold-volume documentation status; the tiered-storage facts the probe added, including the
coldVolumes local path form; the missing cold-to-hot warm-back; and the list of items still
unmeasured.

**Non-Goals.** The cold-volume gate measurement recorded by its own record; the owner's
remaining decisions; paid-licence billing; a second host or wide-area network; any
requirement or package change.

## Measured results

| Observation                                        | Result                                                                              |
| -------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Policy read back from `schema(db)`                 | retentionHours 720, hoursToColdVolume 120, retentionDimension 0                     |
| Migration tasks of `moveHotDataToColdVolume(1000)` | 35 LoadRebalance tasks, all Finished; partitions 2026-11-16 to 2026-12-20           |
| Chunk permissions after migration                  | 35 chunks READ_ONLY; 5 hot day chunks (2026-12-21 to 2026-12-25) READ_WRITE         |
| Cold volume / hot storage                          | 40,386,625 bytes in 175 files / 5,785,663 bytes in 30 files                         |
| `select` on a cold partition                       | 100,000 rows                                                                        |
| `update` and `append!` on a cold partition         | refused: `openChunks failed on '/tier/20261206/2', chunk … is not allowed to write` |
| One-day sum, median of five runs                   | hot 2.23 ms, cold 2.12 ms (before migration: hot 2.25 ms, cold 2.23 ms)             |
| `coldVolumes=file:/cold/<ALIAS>`                   | written to `clusterDemo/cold/dnode1` (relative path)                                |
| `coldVolumes=file:///cold/<ALIAS>`                 | written to `/cold/dnode1`, 20,857,956 bytes in 110 files, 22 tasks                  |

The cold and hot volumes were on the same container disk and the OS page cache was warm, so
the timing shows the path works and does not measure an HDD or S3 latency.

## Decisions

- **Record the HA stream mechanism from the documentation.** Cluster mode only;
  `streamingHAMode=raft`; `streamingRaftGroups` with at least three nodes per group and a
  group id of 2 or more; `persistenceDir` and `streamingHALogDir` (SSD recommended, since
  each batch fsyncs the Raft log); `haStreamTable` with an optional key column for
  deduplication; the Leader writes the log, replicates it and writes the data file before
  answering; NotLeader with client `highAvailabilitySites`; subscribers with `reconnect=true`
  and `persistOffset=true`.
- **Quote DolphinDB's own benchmark without claiming it as a local measurement.** Three
  servers, 10GbE, SSD Raft log, HDD persistence: 11 columns, one thread, batches of 100 rows
  reached 97.2% of the normal table's throughput, batches of 1 row 44.3% and batches of
  10,000 rows 71.5%; 211 columns, four threads, batches of 100 rows 57.9%.
- **Record OSS as unmeasured.** `coldVolumes` takes a local path or `s3://`; an S3 path needs
  the AWS plugin and the `s3AccessKeyId`, `s3SecretAccessKey`, `s3Region` and `s3Endpoint`
  settings (`s3Endpoint` without a scheme, an optional trailing boolean `true` for HTTP).
  DolphinDB documents neither OSS nor the OSS S3-compatible endpoint; no OSS bucket or
  credential was available.
- **Record the coldVolumes path form.** An absolute local path needs `file:///`; `file:/`
  followed by a path without the leading slash was read as relative.
- **Record the missing warm-back.** The documentation gives no function that moves a cold
  partition back to the hot volumes; a warm-back stays a re-write or a lake re-import.
- **Keep the rest of DR-0078 in force.** Only `relations.updated_by` and a passage under
  Evidence and Revisit are added to DR-0078.

## Risks / Trade-offs

- The probe ran on one host with the community licence (at most 3 nodes) and a local cold
  volume on the same disk; the HA stream write rate, an HDD or S3 cold volume and a second
  host stay unmeasured.
- The HA stream benchmark figures are DolphinDB's own, measured on three servers with 10GbE
  and an SSD Raft log; they are a reference, not a local measurement.
- The tiered-storage timing is warm-cache loopback; it does not bound production cold reads.
- OSS as a cold volume rests on OSS's S3 compatibility, which was not exercised.

## Verification

- OpenSpec validation with `skip_specs: true`, the documentation checks, and
  `ethos lane format --check` pass on the changed files.
- DR-0078 lists DR-0080 under `relations.updated_by` and carries the "(Added to by DR-0080.)"
  passage; `docs/decisions/README.md` shows the DR-0078 row as "Accepted, updated by DR-0080"
  and a DR-0080 row as Accepted on 2026-12-26.
