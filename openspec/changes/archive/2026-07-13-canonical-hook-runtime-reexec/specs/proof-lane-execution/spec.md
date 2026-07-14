# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Git Hooks Guard The Runtime Floor Before Repo Imports

Tracked Git hook entrypoints MUST resolve the canonical Python 3.12 runtime before importing
repository hook modules so commit, checkout, merge, rewrite, and push stages fail closed with an
actionable runtime-floor diagnosis instead of crashing on old-interpreter import errors. When an
import-ready canonical project interpreter is available and differs from the current executable, the
entrypoint MUST re-exec under that interpreter even when the current executable already meets the
runtime floor. Local branch-publication proof lanes MUST include changed-test coverage for
governance-critical githook entrypoint edits before hosted portability lanes become the first
structural test execution.

#### Scenario: old outer Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND the active worktree or primary `dev` worktree has an executable Python 3.12 host env
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the real hook implementation MUST continue to run from the canonical hook-family package

#### Scenario: supported noncanonical Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` that
  meets the repository runtime floor
- AND the active worktree or primary `dev` worktree has an import-ready canonical Python host env
- AND the canonical executable differs from the outer executable
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the re-exec marker MUST bound the handoff to one transition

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
