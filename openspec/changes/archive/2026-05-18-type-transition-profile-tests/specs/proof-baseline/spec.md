# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Transition Profile Flow Proof Tests Stay Type-Checkable

Transition profile-flow proof tests that are explicitly targeted by repository quality tooling MUST
avoid known typing diagnostics from generic pytest fixtures or untyped nested JSON payload
assertions.

#### Scenario: targeted transition proof tests are type-checkable

- GIVEN transition profile-flow tests exercise controlled transition runs, workcells, capsules, and
  local filesystem proof closures
- WHEN the repository `ty` quality command targets those tests directly
- THEN the tests MUST pass without diagnostics
- AND the typing fixes MUST preserve the existing runtime assertions and payload semantics
