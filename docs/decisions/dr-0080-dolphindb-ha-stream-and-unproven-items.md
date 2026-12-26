---
subject: di-effect:decision:dolphindb-ha-stream-and-unproven-items
role: decision
state: canonical
decision_id: DR-0080
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0078
  updated_by: DR-0082
---

# DR-0080: DolphinDB HA Stream Table Mechanism, the OSS Cold Volume Status and the Remaining Unproven Items

## Context

On 2026-12-26 the owner asked what still waited for confirmation and asked to dig deeper into
DolphinDB's unproven items and mechanisms (12:12 CST). DR-0078 recorded the HA stream
requirement and tiered storage but left the HA stream write rate, the OSS cold volume, the
DolphinDB server on a second host and a physical second host or wide-area network unmeasured.
The session then read the DolphinDB 3.00.6 official documentation on HA stream tables, tiered
storage, setRetentionPolicy, moveHotDataToColdVolume, function configuration and the AWS
plugin, and ran a tiered-storage probe on DolphinDB 3.00.6 community edition in a
single-machine cluster container (one controller, one agent, one data node; 2 CPUs; the
licence reported a maximum of 3 nodes). The probe created an OLAP database partitioned by
trade date over 40 synthetic days of 100,000 rows each (2026-11-16 to 2026-12-25), set the
policy with retentionHours 720 and hoursToColdVolume 120, and triggered the migration with
moveHotDataToColdVolume(1000). The cold-volume latency measurement is recorded with the
cold-volume gate; this record carries the HA stream table mechanism and DolphinDB's own
benchmark, the OSS cold-volume status, the tiered-storage facts the probe added, and the
items still unproven.

## Decision

**The HA stream table mechanism and DolphinDB's benchmark are recorded; the OSS cold volume,
the cold-volume read latency on HDD or S3, the HA stream write rate on this host, a second
host and the cold-to-hot warm-back stay unproven.**

- **HA stream tables.** They exist only in cluster mode. `streamingHAMode=raft` turns on Raft;
  `streamingRaftGroups` gives each group at least three data or compute nodes in the form
  `groupId:node1:node2:node3`, with a group id of 2 or more, and the documentation recommends
  placing a group's nodes on different servers. `persistenceDir` holds the stream table data
  and `streamingHALogDir` the Raft log; each batch fsyncs the Raft log, so the documentation
  recommends an SSD for the log (an HDD fsync of 10 to 30 ms is named as a risk).
  `haStreamTable(raftGroup, table, tableName, cacheLimit, [keyColumn], [retentionMinutes])`
  creates the table; a key column filters duplicate rows. A producer writes to the Leader,
  which writes the Raft log, replicates the log to the Followers and writes the data file
  asynchronously, and answers the producer only after both the replication and the data write
  finish. A Follower writes the received log to its data file asynchronously. A write to a
  Follower raises NotLeader, and clients given `highAvailabilitySites` switch to the new
  Leader. Subscribers use `reconnect=true` and `persistOffset=true`; a group of three tolerates
  one failed node.
- **DolphinDB's HA stream benchmark.** The documentation's own measurement (three servers on
  a 10GbE network, Raft log on SSD, table data on HDD, synchronous persistence without
  compression, writer on the Leader's server; not measured on this host): for 11 columns and
  one thread, batches of 100 rows reached 2,383 rows/s against 2,451 normal (97.2%), batches
  of 1,000 rows 95.9%, batches of 1 row 44.3% (671.9 against 1,515.8) and batches of 10,000
  rows 71.5%; four threads with batches of 100 rows reached 97.1% and with batches of 10,000
  rows 60.0%. For 211 columns, one thread with batches of 100 rows reached 94.5%, four threads
  with batches of 100 rows 57.9%, and batches of 1,000 rows 74.2%. The documentation's
  conclusion is that the Raft log fsync and replication cost is small for batches of 100 to
  1,000 rows and for wide rows, and large for very small batches.
- **OSS as a cold volume.** The tiered-storage page accepts a local directory (`file:` path)
  or an `s3://` path in `coldVolumes`, several separated by commas; an S3 path needs the AWS
  plugin loaded (`preloadModules=plugins::awss3` on the function configuration page,
  `plugins::aws` in the tiered-storage example) and `s3AccessKeyId`, `s3SecretAccessKey`,
  `s3Region` and optionally `s3Endpoint`; credentials may be left to the plugin's own
  provider chain. `s3Endpoint` must not carry `http://` or `https://`, and an optional
  trailing boolean `true` selects HTTP instead of the default HTTPS. Alibaba Cloud OSS
  publishes an S3-compatible endpoint `s3.oss-{region}.aliyuncs.com`, but DolphinDB's
  documentation names neither OSS nor this endpoint, and no OSS bucket or credential was
  available, so OSS as a cold volume remains unmeasured.
- **Tiered storage, added by the probe.** `setRetentionPolicy(db, 720, 0, 120)` was accepted
  and `schema(db)` read back retentionHours 720, hoursToColdVolume 120 and retentionDimension 0. `moveHotDataToColdVolume(1000)` created 35 LoadRebalance recovery tasks, all Finished, and
  moved the 35 partitions of 2026-11-16 to 2026-12-20 to the cold volume: `getClusterChunksStatus`
  reported those 35 chunks READ_ONLY and the five hot day chunks of 2026-12-21 to 2026-12-25
  READ_WRITE. The cold directory held 40,386,625 bytes in 175 files and hot storage 5,785,663
  bytes in 30 files. A `select` on a cold partition returned its 100,000 rows; an `update` and
  an `append!` were refused with an openChunks failure saying the chunk is not allowed to
  write. After `clearAllCache()`, a one-day sum took a median of 2.23 ms on a hot
  partition and 2.12 ms on a cold partition (2.25 and 2.23 ms before the migration). Both
  volumes were on the same container disk, so this shows the path works and does not measure
  an HDD or S3 latency. The documentation states the automatic check runs hourly, each
  database once a day, over the migration band [now − hoursToColdVolume − 10 days, now −
  hoursToColdVolume) and the deletion band [now − retentionHours − 10 days, now −
  retentionHours); `moveHotDataToColdVolume(checkRange)` (default 240 hours) forces a wider
  range on the current node; retentionHours must exceed hoursToColdVolume by more than 7 days
  (168 hours), both intervals must be multiples of the partition granularity, and the partition
  scheme must contain a DATE or DATEHOUR column; a partition is unavailable during migration;
  with several `coldVolumes` a partition lands on one at random; and `dropTable`,
  `dropPartition` and `dropDatabase` delete the cold objects too.
- **coldVolumes local path form.** `file:/cold/<ALIAS>` was read as a relative path and
  wrote to `clusterDemo/cold/dnode1`; `file:///cold/<ALIAS>` wrote to the absolute
  `/cold/dnode1` (20,857,956 bytes, 110 files, 22 tasks). An absolute local cold path
  therefore needs the three-slash form.
- **Cold-to-hot warm-back.** The documentation gives no function or procedure that moves a
  cold partition back to the hot volumes; a warm-back has to re-write the data or re-import
  it from the lake, and was not tested.

Still unmeasured: the HA stream write rate on this host (it needs a Raft group of at least
three nodes, and the community licence reported a maximum of 3 nodes, so it also needs the
paid licence); the OSS cold volume; cold-volume read latency on an HDD or S3; the DolphinDB
server on a second host; a physical second host or wide-area network; the scheduled hourly
migration and deletion check (the probe used the manual trigger); and the cold-to-hot
warm-back. Paid-licence billing stays deferred by the owner.

## Alternatives Rejected

- **Treating DolphinDB's HA stream benchmark as a measurement on this host.** It was measured
  on three servers with 10GbE and an SSD Raft log; this host has one server and a community
  licence limited to 3 nodes.
- **Treating the S3-compatible endpoint as proof that OSS works as a cold volume.** DolphinDB
  documents only the AWS plugin and S3; OSS's S3 compatibility has its own limits and was not
  exercised.
- **Treating the same-disk cold read time as the cold-tier latency.** Both volumes shared one
  container disk and the OS page cache was warm.
- **Assuming a documented warm-back function.** None is documented; the DR-0060 warm-back
  stays a re-write or a lake re-import.
- **Calling the manual trigger the scheduled check.** The hourly check that performs the
  automatic migration and deletion was not waited for.

## Consequences and Boundary

DR-0078 is updated in part: `relations.updated_by` lists DR-0080, and the passage DR-0080 adds
under Evidence and Revisit carries "(Added to by DR-0080.)" with its link. The rest of DR-0078
stays in force; its strategy and partition scheme are unchanged. This record changes no
requirement, package or behaviour. The probe's script, configuration and results stay in the
ignored local evidence directory `build/evidence/dolphindb-tiered/`.

## Evidence and Revisit

The owner asked on 2026-12-26 (12:12 CST): "待我确认的还有哪些？ DolphinDB 的未证实项和机制再深挖下".
The probe ran on 2026-12-26 against DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a
Docker container over loopback: `build/evidence/dolphindb-tiered/tiered_probe.py`,
`tiered_results.json`, the cluster configuration files and the node logs. Documentation read:
the 3.00.6 tiered-storage page, the setRetentionPolicy and moveHotDataToColdVolume pages, the
function configuration page (coldVolumes, s3AccessKeyId, s3SecretAccessKey, s3Region,
s3Endpoint), the AWS plugin page, the HA stream page (streamingHAMode, streamingRaftGroups,
haStreamTable, the benchmark tables), the startDataNode page and Alibaba Cloud OSS's AWS SDK
access page.

Revisit when the owner answers the remaining items; when a paid licence, an OSS bucket, an
HDD or S3 cold volume or a second host is available; when the scheduled hourly check can be
observed; or when a DolphinDB 3.x release adds a warm-back function or changes stream tables
or tiered storage.

On 2026-12-26 the owner answered that no dedicated warm-back path is built, the licence is
covered by existing procurement for a trial or official licence, and the resources for the
unproven items exist and are deferred to later. (Added to by
[DR-0082](dr-0082-dolphindb-owner-answers.md).)
