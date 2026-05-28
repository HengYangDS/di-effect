# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Governance Proof Lanes Preserve Semantics While Reducing Repeated Work

Governance proof lanes MUST preserve the same governed target scope, diagnostics, and failure
behavior as the uncached serial implementation, and MAY use repo-state cache hits, host-scaled
worker selection, shared per-process policy state, and conservative source prefilters to reduce
repeated runtime work.

#### Scenario: strict quality profiles apply to governance proof doubles

- GIVEN a focused unit test uses fake callables to prove a governance cache, scanner, or policy
  runtime path
- WHEN full publication policy runs strict quality profiles over that changed proof asset
- THEN fake `*args` and `**kwargs` signatures MUST remain typed
- AND callable values recovered from generic keyword payloads MUST use explicit typed recovery
- AND the proof lane MUST NOT add a strict-audit exception for the test double
