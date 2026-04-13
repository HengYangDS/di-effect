# Delta for Proof Lane Execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Serial Hook Shadow Runtime Avoids Wrapper Python Startup

Serial Docker-backed hook shadow execution MUST use a direct host-side runtime adapter when the
caller already runs inside a host Python hook process, while preserving the retained CLI/manual
shadow entrypoint for non-hook callers.

#### Scenario: pre-commit dispatches one serial Docker shadow command directly

- GIVEN `.githooks/pre-commit` already runs inside a host Python process
- AND it needs to execute one Docker-backed shadow command with streamed output and index-lock retry
- WHEN the hook dispatches that serial shadow lane
- THEN it MUST call the host-side shadow runtime directly instead of spawning
  `python -m scripts.run.run_docker_shadow_exec`
- AND it MUST preserve shadow-root reuse, sync-back behavior, and captured stdout semantics for
  autofix retry decisions

#### Scenario: shared shadow lifecycle uses the same direct runtime

- GIVEN `.githooks/pre-commit` or `.githooks/pre-push` prepares or cleans one reusable shadow root
  for a serial batch
- WHEN the hook performs the lifecycle action
- THEN it MUST call the host-side shadow runtime directly
- AND the shared lifecycle helper MUST stay decoupled from CLI wrapper command construction

#### Scenario: parallel capture lanes retain the wrapper boundary when needed

- GIVEN `.githooks/pre-push` runs parallel Docker-backed template checks with isolated captured output
- WHEN the hook executes those parallel workers
- THEN it MAY keep the existing wrapper-command path for deterministic capture isolation
- AND the serial direct-runtime optimization MUST NOT weaken proof coverage or alter operator-visible results
