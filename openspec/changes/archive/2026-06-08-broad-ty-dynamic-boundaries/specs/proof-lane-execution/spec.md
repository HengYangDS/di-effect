## MODIFIED Requirements

### Requirement: Changed-Scope Proof Graph Pilots Produce Replayable Comparison Evidence

Changed-scope proof graph pilots MUST publish repo-owned artifact packets and advisory
proof-delivery contract packs that compare candidate backend-selected proof closure against the
current repo-local changed-scope baseline before a backend can move beyond advisory status.

#### Scenario: proof-delivery validation keeps dynamic payload keys typed

- GIVEN a proof-delivery contract pack is validated from dynamic JSON-like mappings
- WHEN the validator reads handler membrane backend ids, promotion blockers, or proof graph packet
  runtime-truth fields
- THEN it MUST narrow those mappings to string-key payload semantics before keyed lookup
- AND Python 3.12 ty validation MUST NOT infer an impossible key type for those lookups
- AND missing or malformed mapping payloads MUST still fail validation
