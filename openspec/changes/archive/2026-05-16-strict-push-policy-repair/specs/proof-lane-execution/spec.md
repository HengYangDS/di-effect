# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Push Proof Uses Canonical Governance Surfaces

Strict push proof lanes MUST keep package-owned command result access behind canonical accessors,
MUST publish repo-owned example proof references through the public `di-effect` command plane, MUST
keep optional dependency catalog metadata aligned with tracked package release metadata, and MUST
enforce canonical text, JSON, and external decode boundaries before branch synchronization proceeds.

#### Scenario: push proof repair clears governed drift

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN command-result, transition profile, or optional dependency metadata drift is present
- THEN the proof lane MUST fail with focused governance diagnostics
- AND the repair MUST update the canonical source of truth rather than bypassing the diagnostic
- AND the full fast pytest lane MUST pass before task closeout

#### Scenario: strict push text-boundary repair uses canonical helpers

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN governed runtime or test surfaces read JSON, write JSON, read text, open text handles, or
  decode external bytes
- THEN those surfaces MUST use the canonical stdlib, process-result, or test helper boundary
  instead of direct `json`, `Path.read_text`, `Path.open`, or best-effort `bytes.decode` calls
- AND the text-boundary proof MUST pass before task closeout
