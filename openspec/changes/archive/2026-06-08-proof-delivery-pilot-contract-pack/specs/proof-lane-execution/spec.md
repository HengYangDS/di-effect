## MODIFIED Requirements

### Requirement: Changed-Scope Proof Graph Pilots Produce Replayable Comparison Evidence

Changed-scope proof graph pilots MUST publish repo-owned artifact packets and advisory
proof-delivery contract packs that compare candidate backend-selected proof closure against the
current repo-local changed-scope baseline before a backend can move beyond advisory status.

#### Scenario: proof delivery contract pack joins Pants and Dagger membranes

- GIVEN a changed-scope proof-delivery pilot is prepared
- WHEN the contract pack is built
- THEN it MUST include a Pants proof-selection handler membrane
- AND it MUST include a Dagger proof-delivery handler membrane
- AND both membranes MUST keep support status at target-design
- AND semantic authority MUST remain in repo-owned ProofGraphIR, TransitionPlanIR, evidence, and
  Chronicle facts

#### Scenario: proof graph false negatives block advisory promotion

- GIVEN the Pants candidate closure misses a policy gate, target, skipped target, or test selected
  by the repo-local baseline
- WHEN the proof-delivery contract pack evaluates promotion
- THEN advisory promotion MUST be blocked
- AND the blocker list MUST identify proof graph false negatives
- AND runtime activation MUST remain forbidden

#### Scenario: missing delivery parity blocks advisory promotion

- GIVEN the Pants proof graph comparison has no false negatives
- AND Dagger delivery evidence parity has not been proven
- WHEN the proof-delivery contract pack evaluates promotion
- THEN advisory promotion MUST be blocked
- AND runtime activation MUST remain forbidden

#### Scenario: advisory success is not runtime activation

- GIVEN the proof graph comparison has no false negatives
- AND Dagger delivery evidence parity is proven
- WHEN the proof-delivery contract pack evaluates promotion
- THEN advisory promotion MAY pass
- AND runtime activation MUST remain forbidden
