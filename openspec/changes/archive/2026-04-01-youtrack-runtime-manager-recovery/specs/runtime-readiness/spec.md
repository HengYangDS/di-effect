# Delta for runtime-readiness

______________________________________________________________________

## ADDED Requirements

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

#### Scenario: script entrypoints reuse the package-owned recovery implementation

- GIVEN a maintenance or script entrypoint needs local YouTrack admin recovery behavior
- WHEN it dispatches the recovery flow
- THEN it MUST reuse `di_effect_tooling.work_tracking.youtrack_admin_recovery`
- AND the script entrypoint MUST stay a thin cross-platform wrapper around that package-owned logic
