---
subject: di-effect:decision:dolphindb-s3-cold-volume-xhost-gate
role: decision
state: canonical
decision_id: DR-0084
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0084: DolphinDB S3 Cold Volume Beyond Loopback Measured Across a VM Bridge

## Context

DR-0081 measured the S3 cold volume on DolphinDB 3.00.6 community edition against MinIO over
host loopback and left a real S3 bucket and a wide-area network unmeasured. DR-0060 lists
cross-host object-storage latency among the gates that bound the accepted direction, and DR-0071
and DR-0072 measured that bridge for DuckLake and for the DolphinDB Arrow pull. On 2026-12-26
the owner asked to continue the DR-0060 gate measurements and then to run the S3 cold-volume
probe across the VM bridge. This record is DR-0084 because DR-0082 records the owner's answers
and DR-0083 the automatic tiered-storage check. The same S3 server software at both positions makes the network
path the only difference.

A probe ran DolphinDB 3.00.6 (build 2026.07.07, LINUX_ABI ARM64, community/trial licence) in a
Docker container as a single-machine cluster (one controller, one agent, one data node) with
the AWS plugin installed from the plugin market as in DR-0081. The S3 server was moto 5.1.18,
first on host loopback at 127.0.0.1:18092 (Python 3.12) and then in the Parallels macOS ARM64
guest (macOS 27.0.1, Python 3.9.6) at 10.211.55.12:18091. The data node read the bucket at
host.docker.internal:18092 in the first position and at 10.211.55.12:18091 in the second; the
guest server log shows its requests arriving from 10.211.55.2, the host side of the shared
vmnet bridge. The plugin's createS3Bucket call failed against moto with InvalidLocationConstraint
(HTTP 400), so the bucket ddb-cold was created beforehand with a plain HTTP PUT to the moto root
in both positions. Each position used a fresh OLAP database of 30 synthetic days of 100,000
rows (2026-11-26 to 2026-12-25, 3,000,000 rows), the policy 720/0/120 and
moveHotDataToColdVolume(1000).

## Decision

**The S3 cold volume works the same across the VM bridge: the migration writes the same 25
chunks and 125 objects in the same 4.04 s, cold writes are refused and cold selects return
their rows; the bridge raises the round trip from 1.82 ms to 4.27 ms and the cold one-day sum
median from 24.69 ms to 45.49 ms, while the hot sum stays near 2 ms.**

- **Round trip.** A plain HTTP GET to the moto root took a median of 1.82 ms on host loopback
  and 4.27 ms from the host to the guest.
- **Migration.** moveHotDataToColdVolume(1000) created 25 LoadRebalance tasks, all Finished, in
  4.04 s in both positions; 25 chunks became READ_ONLY and the 7 newest day chunks stayed
  READ_WRITE; the bucket held 125 objects, 28,844,563 bytes under cold/dnode1/CHUNKS/ in both.
- **Read-only and reads.** A cold select returned 100,000 rows in both positions, and an update
  on a cold partition was refused with an openChunks failure in both.
- **Latency.** After clearAllCache(), the median of 5 one-day sum runs, in ms: on loopback moto
  hot 1.91 (1.63 to 2.35) and cold 1.96 (1.68 to 2.03) before the migration, hot 2.21 (2.07 to
  2.46) and cold 24.69 (22.27 to 25.33) after it; on guest moto hot 2.38 (2.15 to 2.92) and
  cold 2.19 (2.17 to 2.51) before, hot 2.54 (1.94 to 2.61) and cold 45.49 (38.14 to 93.64)
  after. The cold median rose about 1.8 times and its top run reached 93.64 ms across the
  bridge; the hot median moved by 0.33 ms.
- **moto against MinIO.** moto on host loopback gave a 24.69 ms cold median where DR-0081
  measured 9.98 ms against MinIO on the same host over loopback; the two are different servers
  and are not compared as a latency figure.

Still unmeasured: a real S3 bucket or a wide-area network; the OSS cold volume; a DolphinDB
server on a second host; a physical second host; the automatic hourly check; a cold volume on
an HDD.

## Alternatives Rejected

- **Treating the loopback moto figure as the bridge baseline for MinIO.** DR-0081's MinIO
  loopback figure and this probe's moto loopback figure come from different S3 servers; the
  bridge comparison uses moto at both positions.
- **Moving the DolphinDB server to the guest instead of the S3 server.** The gate is the
  object-storage path; keeping DolphinDB in its container isolates the bridge on the S3 side.
- **Treating the guest moto figure as a real S3 or wide-area latency.** It is one Parallels
  shared vmnet path on this host.

## Consequences and Boundary

DR-0060 is updated in part: relations.updated_by lists DR-0084, and the passage DR-0084 adds
under Evidence and Revisit carries "(Added to by DR-0084.)" with its link; the rest of DR-0060
stays in force. DR-0081, DR-0082, DR-0083 and DR-0071 stay in force. No requirement, package or behaviour
changes.

## Evidence and Revisit

Measured on 2026-12-26 with dolphindb/dolphindb:v3.00.6 in Docker, moto 5.1.18 on host
loopback and moto 5.1.18 in the Parallels macOS ARM64 guest (10.211.55.12). The script,
configuration, server logs and raw results are in the ignored local evidence directory
build/evidence/dolphindb-s3-cold-volume-xhost: xhost_probe.py, xhost_loopback_moto.json,
xhost_guest_moto.json, run_loopback.out, run_guest.out, config/, log/, moto-host.log and
guest-moto.log.

Revisit when the cold volume sits on a real S3 bucket or Alibaba Cloud OSS or crosses a
wide-area network; when a DolphinDB server runs on a second host; when the automatic hourly
check is observed; or when another DR-0060 gate reports.
