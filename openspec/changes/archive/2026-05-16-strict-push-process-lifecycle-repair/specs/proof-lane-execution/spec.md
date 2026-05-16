# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Push Process Lifecycle Uses Canonical Execution Boundaries

Strict push proof lanes MUST route process execution in changed repo surfaces through canonical
command execution helpers instead of direct process primitives.

#### Scenario: strict push process repair preserves git probe semantics

- GIVEN a changed repo surface needs a bounded local git probe during read-only projection
- WHEN strict branch publication evaluates process lifecycle governance
- THEN the probe MUST execute through the canonical process command boundary
- AND unsuccessful probes MUST preserve the caller's existing failure semantics
