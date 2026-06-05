# Design: harness-maintenance-question-decision-proof

## Decision

`maintenance_questions` stays a read-only queue, but `status=decided` becomes auditable:

- `decision_date` must use `YYYY-MM-DD`.
- `decision_date` must not be before `opened_date`.
- `decision_date` must not be after `last_updated`.
- `proof_refs` must be non-empty and must reference repository artifacts.

The status report projects these fields only when present. Unresolved counts still derive from row
status and do not affect residue status.

## Rationale

The queue represents retained judgment points. A decided row without proof would be another prose
claim. Requiring proof refs keeps decisions tied to repository artifacts while preserving Tao's
boundary: OpenSpec and implementation evidence decide the question; the harness map only projects
the decision.

For `strong-claim-chronicle-evidence`, the selected decision is that stronger completion claims
require bounded Chronicle refs. Retained proof evidence can support the claim, but it cannot replace
Chronicle evidence.

## Alternatives Rejected

- **Move the decided row to residue**: residue tracks implementation closure, while this row tracks
  future-maintenance judgment.
- **Allow prose-only decisions**: this would recreate the original overclaim risk.
- **Require live Chronicle rows in the harness map**: the map should reference the contract and
  implementation proof, not copy runtime state.
