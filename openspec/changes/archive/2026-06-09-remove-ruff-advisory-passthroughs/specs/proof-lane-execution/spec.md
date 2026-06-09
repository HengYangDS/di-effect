# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Ruff Advisory Convergence Shape Avoids Private Passthrough Helpers

Strict Ruff advisory proof execution MUST call canonical token and rule resolver functions directly
when no additional policy, validation, or payload behavior is needed.

#### Scenario: strict Ruff advisory summary uses canonical resolvers directly

- GIVEN strict Ruff advisory execution needs report, summary, and rule resolver values
- WHEN convergence-shape governance evaluates the changed strict Ruff advisory implementation
- THEN the implementation MUST call the canonical Ruff advisory resolver functions directly
- AND local private helper functions MUST NOT be retained when they only forward the same arguments
  to those canonical functions
