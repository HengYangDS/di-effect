# Proposal: Measure the ClickHouse Fallback Gates on Loopback

## Why

DR-0061 scoped ClickHouse as the same-gates fallback for the OLAP layer and named six gates,
none of them measured. Its Change sequence puts the ClickHouse gate Change second. On
2026-12-20 the owner asked to proceed with that step. This Change runs the gates that fit one
loopback host and records their results in a decision record; the gates that need another host,
another node or a vendor quote stay open.

## What Changes

- Add `docs/decisions/dr-0062-clickhouse-gate-measurement.md` with `decision_id: DR-0062`,
  `decision_status: accepted`, `date: 2026-12-20`, `relations.updates: DR-0061`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the loopback Arrow, query and DuckLake-bridge results, the open-source
  JWT finding and the gates that stay open.
- Update `docs/decisions/dr-0061-clickhouse-olap-fallback.md`: add `updated_by: DR-0062` under
  `relations` and an "(Added to by DR-0062.)" mark with its link after the gate sentences it
  adds to.
- Update `docs/decisions/README.md`: the DR-0061 row reads "Accepted, updated by DR-0062" and a
  new row records DR-0062 as Accepted on 2026-12-20.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records gate measurements and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0062-clickhouse-gate-measurement.md`,
  `docs/decisions/dr-0061-clickhouse-olap-fallback.md`, `docs/decisions/README.md`.
- `openspec/changes/clickhouse-gate-measurement/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement scripts and raw
  results stay in the ignored local evidence directory `build/evidence/clickhouse-gate-measurement/`.
