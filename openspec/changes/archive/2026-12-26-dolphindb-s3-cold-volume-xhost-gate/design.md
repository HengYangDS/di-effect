# Design: DolphinDB S3 Cold Volume Gate Probe Across the VM Bridge

## Context

DR-0081 measured the S3 cold volume on DolphinDB 3.00.6 community edition against MinIO over
host loopback. This Change records the same probe against the same S3 server software (moto
5.1.18) at two positions: on host loopback and in the Parallels macOS ARM64 guest across the
VM bridge. No requirement, package or behaviour changes.

## Probe design

- DolphinDB: `dolphindb/dolphindb:v3.00.6` (3.00.6, build 2026.07.07, LINUX_ABI ARM64,
  community/trial licence) in Docker container `ddb-s3x` as a single-machine cluster (one
  controller 8900, one agent 8901, one data node 8902; ports mapped to 18920, 18921, 18922).
  The AWS plugin was installed from the plugin market as in DR-0081.
- Configuration (`cluster.cfg`): `coldVolumes=s3://ddb-cold/cold/<ALIAS>`, `s3AccessKeyId` and
  `s3SecretAccessKey` `minioadmin`, `s3Region=us-east-1`, `preloadModules=plugins::aws`,
  `maxMemSize=3`, `workerNum=2`. The data node was restarted once per position:
  `s3Endpoint=host.docker.internal:18092,true` for host loopback and
  `s3Endpoint=10.211.55.12:18091,true` for the guest. Restarting the data node alone kept the
  controller's earlier copy of `cluster.cfg`, so the container was restarted and the cluster
  started again for the guest position; the data node log then read
  `s3Endpoint = 10.211.55.12:18091`.
- S3 servers: moto 5.1.18 on host loopback at `127.0.0.1:18092` (Python 3.12 under uv) and
  moto 5.1.18 in the Parallels macOS ARM64 guest (macOS 27.0.1, Python 3.9.6, `/tmp/moto-venv`,
  started with launchctl) at `10.211.55.12:18091`. The guest server log shows the data node's
  requests arriving from 10.211.55.2, the host side of the shared vmnet bridge.
- Bucket: `aws::createS3Bucket` against moto 5.1.18 failed with InvalidLocationConstraint
  (HTTP 400); the bucket `ddb-cold` was created beforehand with a plain HTTP PUT to the moto
  root in both positions.
- Data: OLAP database partitioned VALUE by date over 30 synthetic days 2026-11-26..2026-12-25,
  100,000 rows a day (3,000,000 rows), table `tick`; a fresh database per position
  (`dfs://s3xlb` on loopback, `dfs://s3xg` on the guest). Policy
  `setRetentionPolicy(db, 720, 0, 120)`; migration triggered with `moveHotDataToColdVolume(1000)`.
- Measurements: HTTP round trip as the median of 20 GET requests to the moto root; one-day sum
  query latency as the median of 5 runs after `clearAllCache()`, hot and cold before and after
  the migration; recovery task status and count; chunk permissions from
  `getClusterChunksStatus`; objects and bytes from `aws::listS3Object`; a cold select count and
  an update refusal.

## Measured results

- Host loopback moto: HTTP round trip 1.82 ms; migration 4.04 s, 25 LoadRebalance tasks all
  Finished; 25 chunks READ_ONLY and 7 READ_WRITE; 125 objects, 28,844,563 bytes; cold select
  100,000 rows; update refused. One-day sum median of 5, in ms: hot 1.91 (1.63..2.35) and cold
  1.96 (1.68..2.03) before the migration; hot 2.21 (2.07..2.46) and cold 24.69 (22.27..25.33)
  after it.
- Guest moto across the VM bridge: HTTP round trip 4.27 ms; migration 4.04 s, 25 tasks all
  Finished; 25 chunks READ_ONLY and 7 READ_WRITE; 125 objects, 28,844,563 bytes; cold select
  100,000 rows; update refused. One-day sum median of 5, in ms: hot 2.38 (2.15..2.92) and cold
  2.19 (2.17..2.51) before the migration; hot 2.54 (1.94..2.61) and cold 45.49 (38.14..93.64)
  after it.

## Goals / Non-Goals

- Goal: record whether the S3 cold volume works the same across the VM bridge and how its cold
  read latency changes when the object store sits on the other side of the bridge.
- Non-goal: a real S3 bucket or wide-area network; OSS; a DolphinDB server on a second host;
  the automatic hourly check.

## Decisions

- Use the same moto version at both positions so the only difference is the network path.
- Keep the data node inside the Docker container and move only the S3 server to the guest, so
  the measurement isolates the object-storage path and not the DolphinDB server.
- Create the bucket with a plain HTTP PUT because the plugin's create call is refused by moto.

## Risks / Trade-offs

- moto 5.1.18 on host loopback is not MinIO; its 24.69 ms cold median is higher than the 9.98 ms
  DR-0081 measured against MinIO over loopback, so the two loopback figures are not compared.
- The bridge figure covers one Parallels shared vmnet path on this host, not a physical network
  or a wide-area network.

## Verification

- `xhost_probe.py` wrote `xhost_loopback_moto.json` and `xhost_guest_moto.json`; the
  configuration, data-node, controller, agent and moto server logs are kept beside them.
- `openspec validate --all --strict --json`, `ethos lane format --check` and the repository's
  documentation checks pass on the changed files.
