# Proposal: Record the DolphinDB Access Token Follow-up and the Licence Limits

## Why

DR-0076 measured short-lived credentials on DolphinDB 3.00.6 (build 2026.07.07), where
`createAccessToken` was not recognised, and left HA stream write rate and the paid licence
unmeasured. On 2026-12-26 the owner asked which items remained unproved and to verify them,
and how DolphinDB's commercial edition differs from the community edition. A newer image,
`dolphindb/dolphindb:v3.00.6.4`, provides the access token; `license()` and the official
product page state the community and enterprise limits. This Change records the follow-up.

## What Changes

- Add `docs/decisions/dr-0077-dolphindb-token-and-licence-followup.md` with `decision_id: DR-0077`,
  `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0076`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the access token measurement on v3.00.6.4 and the licence limits.
- Update `docs/decisions/dr-0076-dolphindb-o3-capability-gate.md`: add `updated_by: [DR-0077]`
  and a "(Added to by DR-0077.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0076 row reads "Accepted, updated by DR-0077" and a
  new row records DR-0077 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and a licence statement and changes no requirement; it
sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0077-dolphindb-token-and-licence-followup.md`,
  `docs/decisions/dr-0076-dolphindb-o3-capability-gate.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-token-and-licence-followup/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The script and raw results stay in
  the ignored local evidence directory `build/evidence/dolphindb-o3-gates/`.
- Out of scope: HA stream write rate, paid-licence billing, a DolphinDB server on a second
  host, and a physical or wide-area second host.
