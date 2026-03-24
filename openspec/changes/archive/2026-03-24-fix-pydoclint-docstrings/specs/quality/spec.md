# Delta for Quality

---

## ADDED Requirements

### Requirement: Policy-Governed Helper Docstrings Stay Pydoclint-Compliant

Private helper functions in repository-governed modules MUST satisfy the active pydoclint contract when those modules are covered by policy lanes.

#### Scenario: Helper docstring misses required sections

- GIVEN a governed helper function without the required `Args` or `Returns` sections
- WHEN pydoclint runs in the policy lane
- THEN the violation MUST be reported
- AND the change MUST not be considered quality-complete until the docstring matches the lint contract

#### Scenario: Documentation-only compliance fix preserves behavior

- GIVEN a change that updates helper docstrings to satisfy pydoclint
- WHEN the runtime or unit tests execute after the edit
- THEN behavior MUST remain unchanged
- AND the quality lane passes without introducing new docstring violations
