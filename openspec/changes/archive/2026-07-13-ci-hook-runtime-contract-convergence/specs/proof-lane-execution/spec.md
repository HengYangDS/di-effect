# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Git Hooks Guard The Runtime Floor Before Repo Imports

Tracked Git hook entrypoints MUST resolve an import-ready canonical Python 3.12 project runtime
before importing repository hook modules so commit, checkout, merge, rewrite, and push stages fail
closed with an actionable runtime-floor diagnosis instead of crashing on old-interpreter import
errors. When an import-ready canonical project interpreter is available and differs from the current
executable, the entrypoint MUST re-exec under that interpreter even when the current executable
already meets the runtime floor. A normal hook MUST prefer the active or primary project host env
over an arbitrary `DI_EFFECT_PYTHON` override; an external override MAY be selected only when the
bounded child explicitly sets `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1`. Candidate admission MUST prove
both the Python floor and the hook bootstrap's required import dependencies. Local
branch-publication proof lanes MUST include changed-test coverage for governance-critical githook
entrypoint edits before hosted portability lanes become the first structural test execution.

#### Scenario: old outer Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND the active worktree or primary `dev` worktree has an import-ready Python 3.12 host env
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the real hook implementation MUST continue to run from the canonical hook-family package

#### Scenario: normal hook ignores an unbounded external interpreter override

- GIVEN a normal tracked Git hook has an active or primary import-ready project host env
- AND `DI_EFFECT_PYTHON` names a version-compatible external interpreter
- AND `DI_EFFECT_ALLOW_EXTERNAL_PYTHON` is absent
- WHEN the hook resolves its interpreter before repository imports
- THEN it MUST select the canonical project host-env interpreter
- AND it MUST NOT select the external override merely because its version meets the Python floor

#### Scenario: bounded child explicitly admits an external interpreter override

- GIVEN a bounded child sets `DI_EFFECT_PYTHON` to an import-ready external interpreter
- AND it explicitly sets `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1`
- WHEN the hook resolver evaluates candidates
- THEN it MAY select that external interpreter
- AND the explicit opt-in MUST remain required for that override path

#### Scenario: candidate missing hook imports is rejected before re-exec

- GIVEN a candidate interpreter meets the Python version floor
- AND it cannot import a dependency required by the hook bootstrap
- WHEN the hook resolver probes the candidate
- THEN it MUST reject the candidate before re-exec
- AND it MUST continue to an import-ready canonical candidate or emit the existing actionable
  runtime-floor diagnosis

#### Scenario: missing host env fails with an actionable runtime-floor message

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND no supported canonical host-env interpreter is discoverable
- WHEN the hook starts
- THEN the entrypoint MUST fail before importing repo hook modules
- AND stderr MUST name the Python 3.12 floor and direct the operator to
  `di-effect env python --ensure`

#### Scenario: governance-critical branch publication runs changed githook tests

- GIVEN a branch publication changes a tracked top-level `.githooks/<hook-name>` entrypoint
- AND the diff triggers the governance-critical full-policy pre-push path
- WHEN the standard branch pre-push plan is assembled
- THEN `policy_full_triggered` MUST run
- AND `changed_tests_fast` MUST also run even when strict mode is not requested
- AND the selected changed tests MUST include the githook entrypoint shape regression before remote
  hosted portability lanes execute

#### Scenario: supported noncanonical Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` that
  meets the repository runtime floor
- AND the active worktree or primary `dev` worktree has an import-ready canonical Python host env
- AND the canonical executable differs from the outer executable
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the re-exec marker MUST bound the handoff to one transition
