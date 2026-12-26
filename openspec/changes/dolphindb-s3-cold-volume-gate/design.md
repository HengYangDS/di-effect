# Design: DolphinDB S3 Cold Volume (Tiered Storage) Gate Probe on MinIO

## Context

DR-0079 measured the tiered-storage cold volume as a local directory on DolphinDB 3.00.6
community edition; DR-0080 recorded that the tiered-storage page accepts an `s3://` path in
`coldVolumes` with the AWS plugin loaded (`preloadModules=plugins::aws` on the tiered-storage
page, `plugins::awss3` in the configuration reference) and the `s3AccessKeyId`,
`s3SecretAccessKey`, `s3Region` and `s3Endpoint` settings, with `s3Endpoint` without a scheme
and an optional trailing boolean `true` for HTTP. DR-0080 left the OSS cold volume, the S3
cold-volume read latency and the scheduled check unmeasured. This Change records a probe of
the S3 path on MinIO over loopback. No requirement, package or behaviour changes.

## Probe design

- Servers: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker container `ddb-s3` as a single-machine cluster (one
  controller 8900, one agent 8901, one data node 8902; 2 CPUs, 6 GB) and
  `bitnamilegacy/minio:latest` as container `minio-ddb` with port 19000 on the host and bucket
  `ddb-cold`. The data node reached MinIO at `host.docker.internal:19000`.
- Configuration (`cluster.cfg`): `coldVolumes=s3://ddb-cold/cold/<ALIAS>`,
  `s3AccessKeyId=minioadmin`, `s3SecretAccessKey=minioadmin`, `s3Region=us-east-1`,
  `s3Endpoint=host.docker.internal:19000,true`, `preloadModules=plugins::aws`. The AWS plugin
  was installed from the plugin market (`installPlugin("aws")`, version 3.00.6.2) and the data
  node restarted to preload it.
- Data: OLAP database `dfs://s3tier` partitioned VALUE by date over 30 synthetic days
  2026-11-26..2026-12-25, 100,000 rows a day (3,000,000 rows), table `tick` (cdate, symbol,
  val, qty); policy `setRetentionPolicy(db, 720, 0, 120)`; migration triggered with
  `moveHotDataToColdVolume(1000)` on the data node.
- Measurements: policy readback; recovery task status and count; `getClusterChunksStatus`
  permissions; objects and bytes in the bucket listed through `aws::listS3Object`; cold
  select and update/append refusals; query latency as median of 5 runs after
  `clearAllCache()`; a warm-back attempt by changing the policy to `hoursToColdVolume=1`; a
  second database `dfs://s3drop` (10 days, 10,000 rows a day) for `dropPartition`; and a third
  database `dfs://s3auto` (20 days, 10,000 rows a day) with `setRetentionPolicy` and no
  manual trigger, polled for the automatic hourly check.

## Measured results

- The image did not bundle the AWS plugin; `listRemotePlugins("aws")` listed 3.00.6.2 and
  `installPlugin("aws")` wrote `/data/ddb/server/plugins/aws/PluginAWS.txt`. With
  `preloadModules=plugins::aws` the restarted data node logged `Tiered store : path :
/cold/dnode1, store type : S3, bucket : ddb-cold` and `TieredStorageMgmt init successfully`.
- A first run with `s3Endpoint=host.docker.internal:19000` (default HTTPS) had its
  LoadRebalance tasks Aborted after one trial with curlCode 35, `SSL connect error`,
  `TLS connect error: error:0A00010B:SSL routines::wrong version number`; the bucket held no
  objects and the chunks showed READ_ONLY while reads still returned their rows. With the
  trailing boolean `true` the migration finished.
- `moveHotDataToColdVolume(1000)` created 25 LoadRebalance tasks, all Finished, in 4.08 s; 25
  chunks became READ_ONLY and the 5 newest day chunks (2026-12-21..2026-12-25) stayed
  READ_WRITE. The bucket held 125 objects, 28,844,563 bytes under
  `cold/dnode1/CHUNKS/s3tier/<date>/2/` (chunk.dict and four column files per chunk).
- Cold select returned 100,000 rows; update and append! were refused with openChunks failed
  saying the chunk is not allowed to write.
- Latency after `clearAllCache()`, median of 5 runs, in ms: one-day sum hot 1.66 and cold
  1.67 before the migration; after it hot 2.04 and cold 9.98 (cold runs 9.15, 9.72, 9.98,
  10.31, 13.34). MinIO ran on the same host over loopback HTTP.
- `dropPartition` on a cold partition of `dfs://s3drop` succeeded and the bucket fell from
  185 objects / 35,446,015 bytes to 180 objects / 35,327,107 bytes (5 objects, 118,908 bytes).
- `moveColdDataToHotVolume` does not exist; setting `hoursToColdVolume=1` left the migrated
  chunks READ_ONLY and updates refused.
- `dfs://s3auto` policy set at 16:31:18 CST: the automatic-check result is recorded in the DR
  and the probe output.

## Goals / Non-Goals

- Goal: record whether the S3 cold volume path works on the community edition and what its
  loopback latency, read-only boundary, drop and warm-back behaviour are.
- Non-goal: OSS, a real S3 bucket, a wide-area network, an HDD cold volume, the HA stream
  write rate, paid-licence billing.

## Decisions

- Use MinIO in a Docker container on the host as the S3 endpoint, because no real S3 bucket or
  OSS credential is available and the S3 protocol path is what the community edition's AWS
  plugin can exercise.
- Install the AWS plugin from the plugin market and preload it with `preloadModules=plugins::aws`
  as the tiered-storage example names, then restart the data node; the image does not bundle
  the plugin.
- Give `s3Endpoint` the trailing boolean `true` for HTTP, because the default HTTPS handshake
  against the HTTP MinIO fails.
- Trigger the migration with `moveHotDataToColdVolume(1000)` for the measured run and leave
  `dfs://s3auto` to the automatic hourly check, so the manual path and the scheduled path are
  measured separately.

## Risks / Trade-offs

- MinIO over loopback is not a real S3 or WAN latency; the cold read figure includes the
  local HTTP round trips only.
- The failed HTTPS run left READ_ONLY metadata with no objects in the bucket; the cluster was
  rebuilt with the HTTP boolean for the successful run, so that failure state is recorded as
  observed and not analysed further.

## Verification

- `s3_cold_probe.py` writes `s3_cold_results.json` with the policy, tasks, permissions,
  bucket objects, refusals, latency and drop results; `auto_poll.py` records the automatic
  check.
- `openspec validate --all --strict --json`, `ethos lane format --check` and the repository's
  documentation checks pass on the changed files.
