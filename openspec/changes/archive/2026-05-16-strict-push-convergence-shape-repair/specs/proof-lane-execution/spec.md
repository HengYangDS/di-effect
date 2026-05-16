# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Push Convergence Shape Avoids Private Passthrough Helpers

Strict push proof lanes MUST keep changed convergence-sensitive surfaces free of private helpers
that only forward to canonical callables without adding policy, validation, or payload behavior.

#### Scenario: strict push convergence repair calls canonical selector directly

- GIVEN a changed repo surface needs transition-pack selection
- WHEN strict branch publication evaluates convergence-shape governance
- THEN the surface MUST call the canonical transition-pack selector directly
- AND local private helpers MUST add behavior before they are retained
