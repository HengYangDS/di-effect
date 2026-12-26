---
subject: di-effect:decision:dolphindb-s3-cold-volume-gate
role: decision
state: canonical
decision_id: DR-0081
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
  updated_by: DR-0082
---

# DR-0081: DolphinDB S3 Cold Volume (Tiered Storage) Measured on MinIO Over Loopback

## Context

DR-0079 measured the tiered-storage cold volume as a local directory on DolphinDB 3.00.6
community edition; DR-0080 recorded that the tiered-storage page accepts an `s3://` path in
`coldVolumes` with the AWS plugin loaded (`preloadModules=plugins::aws` on the tiered-storage
page, `plugins::awss3` in the configuration reference) and the `s3AccessKeyId`,
`s3SecretAccessKey`, `s3Region` and `s3Endpoint` settings, with `s3Endpoint` without a scheme
and an optional trailing boolean `true` for HTTP. DR-0080 left the OSS cold volume, the
cold-volume read latency on S3 and the scheduled check unmeasured. On 2026-12-26 the owner
asked to continue advancing the DR-0060 gate measurements. The S3 cold-volume path is
measurable on this host with MinIO over loopback and the community edition's AWS plugin.

A probe ran DolphinDB 3.00.6 (build 2026.07.07, LINUX_ABI ARM64, community/trial licence) in
a Docker container as a single-machine cluster (one controller, one agent, one data node; 2
CPUs) with MinIO in a second container on the host, port 19000, bucket `ddb-cold`. The data
node read MinIO at `host.docker.internal:19000`. `cluster.cfg` set
`coldVolumes=s3://ddb-cold/cold/<ALIAS>`, `s3AccessKeyId` and `s3SecretAccessKey`
`minioadmin`, `s3Region=us-east-1`, `s3Endpoint=host.docker.internal:19000,true` and
`preloadModules=plugins::aws`. The probe created an OLAP database `dfs://s3tier` partitioned
by date over 30 synthetic days of 100,000 rows each (2026-11-26 to 2026-12-25, 3,000,000
rows), set the policy with retentionHours 720 and hoursToColdVolume 120, and triggered the
migration with moveHotDataToColdVolume(1000).

## Decision

**The S3 cold volume works on DolphinDB 3.00.6 community edition against MinIO over loopback:
the AWS plugin installs from the plugin market, the migration writes the chunks as S3 objects,
cold reads go to the bucket, writes are refused and dropPartition deletes the objects;
warm-back has no function, and the OSS cold volume, a real S3 or wide-area latency and the
automatic hourly check stay unproven.**

- **Plugin and configuration.** The image does not bundle the AWS plugin. listRemotePlugins
  listed the aws plugin at 3.00.6.2, installPlugin("aws") wrote it under
  /data/ddb/server/plugins/aws, and with preloadModules=plugins::aws the restarted data node
  logged "Tiered store : path : /cold/dnode1, store type : S3, bucket : ddb-cold" and
  "TieredStorageMgmt init successfully". The configuration reference names
  preloadModules=plugins::awss3 while the tiered-storage example names plugins::aws;
  plugins::aws worked and plugins::awss3 was not tried.
- **s3Endpoint needs the trailing HTTP boolean.** With s3Endpoint=host.docker.internal:19000
  (the default HTTPS) the LoadRebalance tasks were Aborted after one trial with curlCode 35,
  "SSL connect error" and "TLS connect error: error:0A00010B:SSL routines::wrong version
  number"; the bucket stayed empty and the chunks showed READ_ONLY while reads still returned
  their rows. With the trailing boolean true, as the configuration reference documents, the
  migration finished.
- **Migration.** moveHotDataToColdVolume(1000) created 25 LoadRebalance tasks, all Finished,
  in 4.08 s; 25 chunks became READ_ONLY and the 5 newest day chunks (2026-12-21 to 2026-12-25)
  stayed READ_WRITE. The bucket then held 125 objects, 28,844,563 bytes under
  cold/dnode1/CHUNKS/s3tier/20261126/2/ and the other dates (chunk.dict and four column
  files per chunk).
- **Read-only and reads.** A select on a cold partition returned 100,000 rows; update and
  append! were refused with an openChunks failure saying the chunk is not allowed to write.
- **Latency.** After clearAllCache(), median of 5 runs: a one-day sum took 1.66 ms hot and
  1.67 ms cold before the migration; after it 2.04 ms hot and 9.98 ms cold (cold runs 9.15,
  9.72, 9.98, 10.31, 13.34). MinIO ran on the same host over loopback HTTP, so the figure is
  the S3 protocol path and does not measure a real S3 bucket or a wide-area network.
- **dropPartition deletes the cold objects.** On a 10-day database `dfs://s3drop`,
  dropPartition on a cold partition succeeded and the bucket fell from 185 objects /
  35,446,015 bytes to 180 objects / 35,327,107 bytes (5 objects, 118,908 bytes).
- **Warm-back.** There is no moveColdDataToHotVolume function. Setting the policy to
  hoursToColdVolume 1 left the migrated chunks READ_ONLY and updates refused; a warm-back has
  to re-write the data, which was not tested.
- **Automatic hourly check.** On `dfs://s3auto` (20 synthetic days of 10,000 rows a day,
  setRetentionPolicy with hoursToColdVolume 120 at 16:31:18 CST, no manual trigger), the 22
  chunks stayed READ_WRITE, no migration task appeared and the bucket held no objects over
  the next 48 minutes, across the 17:00 hour boundary. The automatic hourly check was not
  observed to migrate the database.

Still unmeasured: the OSS cold volume; cold-volume read latency on an HDD or a real S3 bucket
or a wide-area network; the HA stream write rate on this host (needs a paid licence); paid
licence billing; a DolphinDB server on a second host; a physical second host.

## Alternatives Rejected

- **Treating the loopback MinIO latency as a real S3 or wide-area cold-volume latency.**
  MinIO ran on the same host over loopback HTTP.
- **Treating the S3-compatible MinIO path as proof for Alibaba Cloud OSS.** DolphinDB
  documents the AWS plugin and S3 only; OSS was not tested.
- **Treating the failed HTTPS run as a configuration detail with no effect.** The chunks
  showed READ_ONLY while the bucket held no objects and the rows still read from local data;
  the metadata was not rolled back. The cluster was rebuilt with the HTTP boolean for the
  successful run.

## Consequences and Boundary

DR-0060 is updated in part: relations.updated_by lists DR-0081, and the passage DR-0081 adds
under Evidence and Revisit carries "(Added to by DR-0081.)" with its link; the rest of DR-0060
stays in force. DR-0079 and DR-0080 stay in force. No requirement, package or behaviour
changes.

## Evidence and Revisit

Measured on 2026-12-26 on one host with dolphindb/dolphindb:v3.00.6 and
bitnamilegacy/minio:latest in Docker over loopback. The script, configuration, server logs and
raw results are in the ignored local evidence directory
build/evidence/dolphindb-s3-cold-volume: s3_cold_probe.py, s3_cold_results.json, auto_poll.py,
auto_poll.out, config/ and log/. Documentation read: the DolphinDB AWS plugin page, the
tiered-storage page, the configuration reference for s3Endpoint and the dropPartition page.

Revisit when the cold volume sits on Alibaba Cloud OSS or a real S3 bucket; when the automatic
hourly check is observed; when a DolphinDB 3.x release changes the AWS plugin or tiered
storage; or when another DR-0060 gate reports.

On 2026-12-26 the owner answered that no dedicated warm-back path is built, the licence is
covered by existing procurement for a trial or official licence, and the resources for the
unproven items exist and are deferred to later. (Added to by
[DR-0082](dr-0082-dolphindb-owner-answers.md).)
