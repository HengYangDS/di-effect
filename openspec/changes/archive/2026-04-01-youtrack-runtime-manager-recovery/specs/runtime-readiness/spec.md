# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: YouTrack Runtime Manager Owns Doctor And Recovery Convergence

Local YouTrack doctor and recover actions MUST route through one runtime-manager path so readiness
gating and canonical admin-login convergence share the same authoritative implementation.

#### Scenario: tool-stack doctor resolves to the runtime-manager dry-run path

- GIVEN an operator invokes the local YouTrack doctor action through the canonical
  tool-stack/runtime-manager surface
- WHEN the tool-stack command is resolved
- THEN it MUST launch the package-owned YouTrack runtime-manager dry-run path
- AND the runtime-manager MUST gate provider/runtime readiness before running the admin recovery
  dry-run report

#### Scenario: tool-stack recover stops when provider readiness fails

- GIVEN an operator invokes the local YouTrack recover action through the canonical
  tool-stack/runtime-manager surface
- WHEN the provider/runtime readiness gate fails
- THEN the runtime-manager MUST return the failing status
- AND it MUST NOT run the admin recovery apply path

#### Scenario: outer command surfaces reuse the package-owned recovery implementation

- GIVEN a maintenance or outer command surface needs local YouTrack admin recovery behavior
- WHEN it dispatches the recovery flow
- THEN it MUST reuse `di_effect_tooling.work_tracking.admin_recovery.api`
- AND the outer command surface MUST stay a thin cross-platform wrapper around that package-owned
  logic
