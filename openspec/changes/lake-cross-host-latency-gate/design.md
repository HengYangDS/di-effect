# Design: DuckLake Cross-Host Object-Storage Latency Measured Across a VM Bridge

## Context

DR-0060 names cross-host object-storage latency among the gates; its loopback figures show
mechanism and order of magnitude, not the cross-host case. `proposal.md` states why the record
changes; DR-0071 records the results. This design carries what the run measured and what stays
open. No requirement, package or behaviour changes.

The run used DuckDB 2.0.1 with its bundled `ducklake` extension `08089b16dc`, `threads=1`,
`memory_limit='1GB'`, and a throwaway PostgreSQL 17.12 catalog on the host on 2026-12-25. The
object store was measured at three positions: MinIO DEVELOPMENT.2025-05-24 in Docker on host
loopback (`bitnamilegacy/minio:latest`, the DR-0060 and DR-0070 software), moto 5.2.7 on host
loopback, and moto 5.2.7 in the Parallels macOS ARM64 guest `CI macOS ARM64` (macOS 27.0.1,
Apple M5 Max (Virtual), 6 vCPU, 12 GiB) across the shared vmnet bridge from the host at
10.211.55.2 to the guest at 10.211.55.12. The guest is reached from the host with `prlctl exec`.

Each position had its own PostgreSQL database and its own `DATA_PATH` prefix
(`s3://lake/<tag>/`) with bucket `lake`. For each position the probe recorded:

- raw HTTP on a keepalive connection (100 GETs), on a new connection (20) and TCP connect (20);
- `CREATE TABLE bars (trade_date, symbol, close DECIMAL(18,4), volume) PARTITIONED BY
(trade_date)`;
- 100 single-row commits of 50 rows each, timed individually;
- one insert of 5,000,000 rows into one trade-date partition (`2026-12-25`), one snapshot;
- a warm full scan on the writing connection, then a fresh attach, a fresh full scan and a
  point read of the 5,000,000-row partition.

The script and raw results are in `build/evidence/lake-cross-host-latency/`: `probe.py`,
`probe_results.json` and `network_rtt.txt`. A plain `python3 -m http.server` on each side
measured the bridge itself: keepalive median 0.27 ms on host loopback and 2.29 ms across the
bridge (p90 79.0 ms), TCP connect median 0.04 ms and 3.83 ms, a 20 MB download 0.005 to 0.007 s
on loopback and 0.064 to 0.081 s across the bridge (260 to 330 MB/s). A moto server queried
from the guest's own loopback answered in a median of 1.07 ms, so moto on the guest is not
itself slow.

## Goals / Non-Goals

**Goals.** Measure how the per-request round trip and the bulk write and read times of DuckLake
change when only the object store moves to a second host across a VM bridge, with the same
client, catalog and server software.

**Non-Goals.** A physical or wide-area second host, MinIO or S3 on the second host, Arrow pull
beyond loopback, HA stream write rate, paid-licence billing, row, column and purpose grants
(O3), concurrency, multiple writers and any requirement or package change.

## Measured results

| Part                          | loopback MinIO 127.0.0.1:19000 | loopback moto 127.0.0.1:18092 | guest moto 10.211.55.12:18091 |
| ----------------------------- | ------------------------------ | ----------------------------- | ----------------------------- |
| keepalive GET median / p90 ms | 0.28 / 0.43                    | 1.33 / 1.54                   | 7.41 / 19.83                  |
| new-connection GET median ms  | 0.57                           | 1.34                          | 12.29                         |
| commit of 50 rows median ms   | 9.79                           | 7.38                          | 15.36                         |
| commit p90 / max ms           | 11.38 / 41.07                  | 8.36 / 19.11                  | 27.96 / 49.97                 |
| 5,000,000-row write s         | 0.407                          | 0.463                         | 0.507                         |
| warm full scan s              | 0.065                          | 0.329                         | 0.521                         |
| fresh attach ms               | 273.8                          | 281.4                         | 283.0                         |
| fresh full scan s             | 0.087                          | 0.341                         | 0.398                         |
| point partition read ms       | 44.5                           | 48.5                          | 48.6                          |
| objects under the prefix      | 101                            | 101                           | 101                           |

All three reads returned 5,005,000 rows and the partition sum 12499997500000000.

## Decisions

- **The bridge adds a few milliseconds per request, and it is the commit that pays.** With the
  same moto server, moving the object store across the bridge raised the keepalive round trip
  from 1.33 to 7.41 ms and the DuckLake commit median from 7.38 to 15.36 ms (p90 8.36 to
  27.96 ms). The median per-commit cost about doubles on this path.
- **Bulk write and read are dominated by the host, not the bridge.** The 5,000,000-row write
  rose from 0.463 to 0.507 s and the fresh scan from 0.341 to 0.398 s across the bridge, a few
  tens of milliseconds; the bridge moves about 300 MB/s.
- **Fresh attach and point read did not move.** The Postgres catalog is on the host in every
  position, so the fresh attach stayed at 273.8 to 283.0 ms, and the point partition read,
  which decodes one Parquet file from the same server, stayed at 44.5 to 48.6 ms.
- **MinIO loopback is the software baseline.** MinIO on loopback, the DR-0060 software, gave a
  commit median of 9.79 ms, a 5,000,000-row write of 0.407 s and a fresh scan of 0.087 s; the
  moto loopback figures are its same-software comparison for the bridge.
- **DR-0060 stays accepted.** DR-0071 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The second host is a Parallels macOS guest on the same physical Mac over a shared vmnet
  bridge, not a physical second machine or a wide-area link. Its round trip (2 to 7 ms median,
  p90 up to 80 ms) is higher and more variable than a LAN, so the figure is an upper-side
  illustration of per-request latency, not a production network forecast.
- The second host's object store is moto 5.2.7, a Python S3 implementation, not MinIO or S3;
  loopback MinIO is recorded beside it as the software baseline.
- One early run's guest numbers were inflated (the fresh 5,000,000-row scan read 3.637 s)
  because the moto server's request log was forwarded through `prlctl exec`; the server was
  restarted with its log inside the guest and the recorded run is the clean one with 101
  objects per prefix. A first restart also left the previous guest process listening, so the
  guest process was killed by PID and the port checked closed before the clean run.
- One table, one partition, one insert, one client, `threads=1`; no concurrency and no
  multiple writers.

## Open questions

None for this record. Row, column and purpose grants stay O3, the owner's.
