## MODIFIED Requirements

### Requirement: Changed-Test Proof Subprocesses Isolate Hook Control Env

The repository MUST isolate hook-only environment controls from delegated changed-test subprocesses
and MUST use a managed short pytest temp root so Windows proof paths remain bounded.

#### Scenario: changed tests scrub hook-control env and use managed basetemp

- GIVEN `di-effect test changed` is launched from a hook or policy runtime that already exports
  `DI_EFFECT_CHANGED_FILES_MANIFEST`, `DI_EFFECT_PRE_PUSH_*`, or `DI_EFFECT_HOOK_RUNTIME_REEXEC`
  control env vars
- WHEN it delegates to `di-effect test run`
- THEN it MUST clear the manifest and hook-control env vars from the child test process
- AND it MUST preserve only test-runner env required by the selected proof surface, such as
  `DI_EFFECT_PROPERTY_TESTS`
- AND it MUST pass `--basetemp var/tmp/pytest` so the delegated pytest run uses the managed short
  temp root changed-only scope
