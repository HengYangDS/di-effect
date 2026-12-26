# Proposal: Record the DolphinDB HA Stream Table Mechanism, the OSS Cold Volume Status and the Remaining Unproven Items

## Why

On 2026-12-26 the owner asked what still waited for confirmation and asked to dig deeper into
DolphinDB's unproven items and mechanisms. DR-0078 recorded the HA stream requirement and
tiered storage, leaving the HA stream write rate, the OSS cold volume, the DolphinDB server
on a second host and a physical second host or wide-area network unmeasured. The session
read the DolphinDB 3.00.6 documentation on HA stream tables, tiered storage, the AWS plugin
and function configuration, and ran a tiered-storage probe on DolphinDB 3.00.6 community
edition in a single-machine cluster container. This Change records the HA stream table
mechanism and DolphinDB's own benchmark, the OSS cold-volume status, the tiered-storage
facts the probe added, and the items still unproven in a decision record that updates
DR-0078.

## What Changes

- Add `docs/decisions/dr-0080-dolphindb-ha-stream-and-unproven-items.md` with `decision_id:
DR-0080`, `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0078`,
  and the five sections Context; Decision; Alternatives Rejected; Consequences and Boundary;
  Evidence and Revisit. It records the HA stream table mechanism and DolphinDB's benchmark,
  the OSS cold-volume status, the tiered-storage facts and the local cold path form, the
  missing warm-back function, and the items still unmeasured.
- Update `docs/decisions/dr-0078-dolphindb-storage-query-strategy.md`: add `updated_by: DR-0080`
  under `relations`, and add a "(Added to by DR-0080.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0078 row reads "Accepted, updated by DR-0080" and
  a new row records DR-0080 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and documentation reading and changes no requirement;
it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0080-dolphindb-ha-stream-and-unproven-items.md`,
  `docs/decisions/dr-0078-dolphindb-storage-query-strategy.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-ha-stream-followup/` (proposal, design, tasks).
- No package, test or behaviour is changed. The tiered-storage probe script, configuration and
  results stay in the ignored local evidence directory `build/evidence/dolphindb-tiered/`.
- Out of scope: the cold-volume gate measurement recorded by its own record; the owner's
  remaining decisions (the initial valid-time horizon, the compliance-deletion period, the
  default as-of basis and HASH(SYMBOL) against HASH(SEQ)); paid-licence billing; a DolphinDB
  server on a second host; a physical second host or wide-area network.
