# Spec

---

## MODIFIED Requirements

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

#### Scenario: package recovery module avoids wrapper-only CLI runtime coupling

- GIVEN `di_effect_tooling.work_tracking.admin_recovery.api` is imported by outer command or runtime
  entry surfaces
- WHEN repository policy or static quality gates validate that package module
- THEN the package module MUST NOT require wrapper-only CLI runtime helpers for import or execution
- AND maintenance or outer command surfaces that dispatch the recovery flow MUST reuse
  `di_effect_tooling.work_tracking.admin_recovery.api`
- AND outer command surfaces MAY adapt CLI-specific output and argument handling around that package
  implementation
