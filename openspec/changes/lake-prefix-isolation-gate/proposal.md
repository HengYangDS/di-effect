# Proposal: Measure the DuckLake Object-Storage Prefix Isolation Boundary on MinIO

## Why

DR-0060 lists object-storage prefix isolation and credentials among the gates that bound the
accepted direction. DR-0067 measured the catalog authorization boundary on Postgres and stated
that prefix isolation belongs to the object-store identity policy, which its probe did not run.
On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This Change runs that
gate on a local MinIO server with two DuckLake catalogs whose data paths are two bucket prefixes
and records the results in a decision record.

## What Changes

- Add `docs/decisions/dr-0070-lake-prefix-isolation-gate.md` with `decision_id: DR-0070`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records what a MinIO user policy scoped to one prefix permits and refuses for a
  DuckLake reader and writer, what a read-only policy permits and refuses, what a policy
  without bucket listing permits, and what the Postgres catalog still exposes across prefixes.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0070 under
  `relations.updated_by` and a "(Added to by DR-0070.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0070" and a
  new row records DR-0070 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0070-lake-prefix-isolation-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-prefix-isolation-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement script and raw
  results stay in the ignored local evidence directory
  `build/evidence/lake-prefix-isolation/`.
- Out of scope: row, column and purpose grants (O3), short-lived credentials and STS, bucket
  policies and anonymous access, HA stream write rate, paid-licence billing, cross-host latency,
  and Arrow beyond loopback.
