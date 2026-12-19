# Proposal: Record DR-0060 for the DolphinDB-Primary Lakehouse Fusion

## Why

DR-0059, accepted on 2026-12-18, made the open-format lake the single historical authority and
DolphinDB a rebuildable projection. A further survey of DolphinDB 3.x, local proof-of-concept
runs on MinIO and PostgreSQL, and the owner's ruling of 2026-12-19 reversed that direction:
DolphinDB is the primary warehouse and compute hub, DuckLake is the open lakehouse, and CDC is
used throughout. The Docs Registry fixes a record at acceptance and sends a changed ruling to a
new record, so DR-0060 records the new direction, marks the parts of DR-0059 it replaces, and the
recording Change carries the design and the measured and unmeasured gates.

## What Changes

- Add `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md` with `decision_id: DR-0060`,
  `decision_status: accepted`, `date: 2026-12-19`, `relations.updates: DR-0059`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It states the two authorities by interval, the one-way export and warm-back, the
  DolphinDB engines and roles, streaming with Orca and CDC, the Arrow export, the DuckLake write
  discipline, the semantics kept from DR-0059, the Candidate routes, the gates and the
  unmeasured items.
- Update `docs/decisions/dr-0059-dolphindb-ducklake-fusion.md`: add `updated_by: DR-0060` under
  `relations` and a "(Replaced by DR-0060.)" mark after each of the four sentences or list items
  that DR-0060 replaces: the two historical-authority sentences of Decision, the rejected
  alternative "Keeping DolphinDB as the primary system of record", and the Candidate list in
  Consequences and Boundary.
- Update `docs/decisions/README.md`: the DR-0059 row reads "Accepted, updated by DR-0060" and a
  new row records DR-0060 as Accepted on 2026-12-19.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records the decision and the design and changes no requirement; it sets
`skip_specs: true`. The `data-platform`, `archive-lake`, `research-lake` and `research-factors`
deltas land with the implementing Changes named in `design.md`.

## Impact

- `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`,
  `docs/decisions/dr-0059-dolphindb-ducklake-fusion.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-lake-fusion-revision/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change.
