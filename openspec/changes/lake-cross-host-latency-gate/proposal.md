# Proposal: Measure the DuckLake Cross-Host Object-Storage Latency

## Why

DR-0060 lists cross-host object-storage latency among the gates that bound the accepted
direction, and its loopback figures "show mechanism and order of magnitude on loopback, not
cross-host object-storage latency". DR-0065, DR-0067, DR-0068, DR-0069 and DR-0070 each
measured other gates and left this one unmeasured. On 2026-12-25 the owner asked to continue
the DR-0060 gate measurement. This Change runs that gate with DuckDB and the Postgres catalog
on one host and a second host across the Parallels VM bridge, and records the results in a
decision record.

## What Changes

- Add `docs/decisions/dr-0071-lake-cross-host-latency-gate.md` with `decision_id: DR-0071`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the raw bridge round trip and throughput, the DuckLake commit latency,
  the five-million-row write and read, the fresh attach and the point partition read for the
  object store on loopback MinIO, on loopback moto and on a moto server in a second host
  across the VM bridge.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0071 under
  `relations.updated_by` and a "(Added to by DR-0071.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0071" and a
  new row records DR-0071 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0071-lake-cross-host-latency-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-cross-host-latency-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement script and raw
  results stay in the ignored local evidence directory
  `build/evidence/lake-cross-host-latency/`.
- Out of scope: row, column and purpose grants (O3), HA stream write rate, paid-licence billing,
  Arrow pull speed and type fidelity beyond loopback, a physical or wide-area second host,
  MinIO or S3 on the second host, concurrency and multiple writers.
