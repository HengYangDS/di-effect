# Runtime Boundary Loading Specification

---

## Purpose

Approved runtime loading patterns used to preserve static architecture boundaries.

---

## Requirements

### Requirement: Temporal Maintenance Scripts Respect Layer Boundaries

Temporal maintenance entrypoints MUST avoid static imports that violate the repository's enforced layer direction.

#### Scenario: Maintenance script needs a governance or orchestration helper

- GIVEN a Temporal maintenance command that depends on a helper outside its allowed static import boundary
- WHEN the script resolves that dependency
- THEN it MUST do so through the approved runtime-loading path or local fallback
- AND the architecture gate MUST not detect a static cross-layer import violation

#### Scenario: Integration env constants remain policy-compliant

- GIVEN an integration constants module used by Temporal maintenance workflows
- WHEN it resolves tracked env defaults
- THEN it MUST use the runtime tooling lookup instead of hard-coded cross-layer literals
- AND existing runtime behavior remains intact
