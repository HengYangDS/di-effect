## ADDED Requirements

### Requirement: Git Hooks Guard The Runtime Floor Before Repo Imports

Tracked Git hook entrypoints MUST resolve the canonical Python 3.12 runtime before importing
repository hook modules so commit, checkout, merge, rewrite, and push stages fail closed with an
actionable runtime-floor diagnosis instead of crashing on old-interpreter import errors.

#### Scenario: old outer Python re-execs into the canonical host env

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND the active worktree or primary `dev` worktree has an executable Python 3.12 host env
- WHEN the hook starts
- THEN the entrypoint MUST resolve that host-env interpreter before importing repo hook modules
- AND it MUST re-exec the same hook under that interpreter
- AND the real hook implementation MUST continue to run from the canonical hook-family package

#### Scenario: missing host env fails with an actionable runtime-floor message

- GIVEN Git invokes a tracked `.githooks/<hook-name>` entrypoint through an outer `python` older
  than the repository runtime floor
- AND no supported canonical host-env interpreter is discoverable
- WHEN the hook starts
- THEN the entrypoint MUST fail before importing repo hook modules
- AND stderr MUST name the Python 3.12 floor and direct the operator to
  `di-effect env python --ensure`
