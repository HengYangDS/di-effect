# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: YouTrack Runtime Manager Owns Doctor And Recovery Convergence

Local YouTrack doctor and recover actions MUST route through one runtime-manager path so readiness
gating and canonical admin-login convergence share the same authoritative implementation.

#### Scenario: tool-stack doctor resolves to the runtime-manager dry-run path

- GIVEN an operator runs `python -m di_effect_tooling.tools.stacks run youtrack doctor`
- WHEN the tool-stack command is resolved
- THEN it MUST launch `scripts.maintenance.manage_youtrack_runtime doctor`
- AND the runtime-manager MUST gate provider/runtime readiness before running the admin recovery
  dry-run report

#### Scenario: tool-stack recover stops when provider readiness fails

- GIVEN an operator runs `python -m di_effect_tooling.tools.stacks run youtrack recover`
- WHEN the provider/runtime readiness gate fails
- THEN the runtime-manager MUST return the failing status
- AND it MUST NOT run the admin recovery apply path

#### Scenario: package recovery module avoids script-only CLI runtime coupling

- GIVEN `di_effect_tooling.work_tracking.youtrack_admin_recovery` is imported by script or runtime
  entry surfaces
- WHEN repository policy or static quality gates validate that package module
- THEN the package module MUST NOT require script-only CLI runtime helpers for import or execution
- AND maintenance or script entrypoints that dispatch the recovery flow MUST reuse
  `di_effect_tooling.work_tracking.youtrack_admin_recovery`
- AND outer script surfaces MAY adapt CLI-specific output and argument handling around that package
  implementation
