# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Push Proof Uses Canonical Governance Surfaces

Strict push proof lanes MUST keep package-owned command result access behind canonical accessors,
MUST publish repo-owned example proof references through the public `di-effect` command plane, and
MUST keep optional dependency catalog metadata aligned with tracked package release metadata before
branch synchronization proceeds.

#### Scenario: push proof repair clears governed drift

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN command-result, transition profile, or optional dependency metadata drift is present
- THEN the proof lane MUST fail with focused governance diagnostics
- AND the repair MUST update the canonical source of truth rather than bypassing the diagnostic
- AND the full fast pytest lane MUST pass before task closeout
