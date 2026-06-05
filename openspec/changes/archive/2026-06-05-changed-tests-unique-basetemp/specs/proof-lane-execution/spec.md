## MODIFIED Requirements

### Requirement: Changed-Test Proof Subprocesses Isolate Hook Control Env

The repository MUST isolate hook-only environment controls from delegated changed-test subprocesses
and MUST delegate pytest basetemp selection to the test-runner owner so each proof run uses isolated
temp state.

#### Scenario: changed tests scrub hook-control env and delegate basetemp ownership

- GIVEN `di-effect test changed` is launched from a hook or policy runtime that already exports
  `DI_EFFECT_CHANGED_FILES_MANIFEST`, `DI_EFFECT_PRE_PUSH_*`, or `DI_EFFECT_HOOK_RUNTIME_REEXEC`
  control env vars
- WHEN it delegates to `di-effect test run`
- THEN it MUST clear the manifest and hook-control env vars from the child test process
- AND it MUST preserve only test-runner env required by the selected proof surface, such as
  `DI_EFFECT_PROPERTY_TESTS`
- AND it MUST NOT append a shared `--basetemp var/tmp/pytest` override
- AND the delegated `di-effect test run` surface MUST own run-specific pytest basetemp selection
