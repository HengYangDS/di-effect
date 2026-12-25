---
subject: di-effect:decision:lake-cross-host-latency-gate
role: decision
state: canonical
decision_id: DR-0071
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0071: The DuckLake Cross-Host Object-Storage Latency Measured Across a VM Bridge

## Context

DR-0060 lists cross-host object-storage latency among the gates that bound the accepted
direction, and states that its loopback figures show mechanism and order of magnitude on
loopback, not cross-host object-storage latency. DR-0065, DR-0067, DR-0068, DR-0069 and
DR-0070 measured other gates and left this one unmeasured. On 2026-12-25 the owner asked to
continue the DR-0060 gate measurement. This record states what happens to DuckLake commit,
write, read and attach times when DuckDB and the Postgres catalog stay on the host and the
object store sits in a second host across the Parallels VM bridge.

## Decision

**With the catalog and DuckDB on one host and the S3-compatible object store across a VM
bridge on a second host, the per-request round trip rises from about one millisecond to
several, the DuckLake commit median roughly doubles, and fresh attach, the five-million-row
write and the partition read move little or not at all.**

- **Setup.** DuckDB 2.0.1 with its bundled `ducklake` extension `08089b16dc`, one thread and a
  throwaway PostgreSQL 17.12 catalog on the host, measured on 2026-12-25 against three object
  stores: MinIO DEVELOPMENT.2025-05-24 in Docker on host loopback (the DR-0060 and DR-0070
  software), moto 5.2.7 on host loopback, and moto 5.2.7 in the Parallels macOS ARM64 guest
  (macOS 27.0.1, Apple M5 Max (Virtual), 6 vCPU, 12 GiB) at 10.211.55.12, reached from the host
  at 10.211.55.2 across the shared vmnet bridge. Each position had its own Postgres database
  and bucket prefix and ended with 101 objects and 5,005,000 rows.
- **Raw round trip.** A keepalive GET to the object store took a median of 1.33 ms (p90 1.54)
  on loopback moto and 7.41 ms (p90 19.83) on guest moto; a new connection took 1.34 and
  12.29 ms. MinIO on loopback took 0.28 ms (p90 0.43). A plain Python HTTP server measured the
  bridge itself at a keepalive median of 2.29 ms (p90 79.0) against 0.27 ms on loopback, TCP
  connect 3.83 ms against 0.04 ms, and a 20 MB download in 0.064 to 0.081 s (260 to 330 MB/s)
  against 0.005 to 0.007 s. The same moto server queried from the guest's own loopback answered
  in a median of 1.07 ms, so moto on the guest is not itself slow.
- **Commit latency.** One hundred single-row commits of 50 rows each had a median of 7.38 ms
  (p90 8.36, max 19.11) on loopback moto and 15.36 ms (p90 27.96, max 49.97) on guest moto;
  loopback MinIO gave 9.79 ms (p90 11.38, max 41.07). The bridge about doubled the commit
  median and raised its spread.
- **Bulk write and read.** Writing 5,000,000 rows into one trade-date partition took 0.407 s on
  loopback MinIO, 0.463 s on loopback moto and 0.507 s on guest moto. A fresh full scan of
  5,005,000 rows took 0.087 s, 0.341 s and 0.398 s; a warm scan took 0.065 s, 0.329 s and
  0.521 s. The bridge added a few tens of milliseconds to a multi-hundred-millisecond write or
  read, not a multiple.
- **Fresh attach and point read.** A fresh attach stayed at 273.8, 281.4 and 283.0 ms across
  the three positions because the catalog is a local Postgres in all of them. A point read of
  the 5,000,000-row partition stayed at 44.5, 48.5 and 48.6 ms, because it decodes one Parquet
  file and roughly the same bytes in each position.

**What follows for the accepted direction.** On a path whose per-request round trip is several
milliseconds, the DuckLake cost that grows is the number of object-store requests per commit,
while bulk transfer and catalog attach are not what the network changes. The measured second
host is a virtual machine on the same Mac; the figures show the shape and upper side of the
per-request effect, not a production network forecast.

## Alternatives Rejected

- **Reading the bridge figures as a wide-area or physical-host measurement.** The second host
  is a Parallels guest on the same physical Mac over a shared vmnet bridge, with a median
  round trip of 2 to 7 ms and p90 up to about 80 ms, higher and more variable than a LAN.
- **Attributing the first run's guest read time to the network.** An early run showed a fresh
  scan of 3.637 s on the guest; the moto server's request log was being forwarded through the
  remote-execution channel. After restarting the server with its log inside the guest, the
  clean run measured 0.398 s. The inflated run was discarded, not recorded.
- **Treating loopback MinIO as the cross-host object store.** MinIO ran on loopback only;
  across the bridge the object store was moto 5.2.7, and the loopback moto position is the
  same-software comparison that isolates the path.
- **Estimating cross-host latency from the loopback figures.** DR-0060's loopback commit and
  scan figures were taken on one host and cannot stand for the second-host case.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070 and DR-0071, and the passage DR-0071 adds under Evidence and Revisit carries
"(Added to by DR-0071.)" with its link; the rest of DR-0060 stays in force. No requirement,
package or behaviour changes; the specifications keep DR-0060's direction.

Still unmeasured: row, column and purpose grants (O3); HA stream write rate; licence billing
for a paid edition; and Arrow pull speed and type fidelity beyond DR-0060's loopback figure.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `lake-cross-host-latency-gate` ran and records the measurement. Measured on one host
and its Parallels macOS guest on 2026-12-25 with DuckDB 2.0.1, `ducklake` `08089b16dc`, a
throwaway local PostgreSQL 17.12 catalog, MinIO DEVELOPMENT.2025-05-24
(`bitnamilegacy/minio:latest`) and moto 5.2.7. The script and raw results are in the ignored
local evidence directory `build/evidence/lake-cross-host-latency/`: `probe.py`,
`probe_results.json` and `network_rtt.txt`.

Revisit when a gate reports (row and column grants, HA stream write rate, paid licence
billing, Arrow fidelity); when a real second host or remote object store is available to
measure; or when the owner answers O3.
