# Delta for Proof Lane Execution

---

## ADDED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted Python portability lanes MUST bootstrap and execute with dependencies and planning behavior
that are compatible with the active matrix interpreter, and MUST reserve host-only tool failures for
the proof lanes that actually execute those tools.

#### Scenario: pre-floor Python lane skips incompatible host-only dev tools

- GIVEN a hosted GitLab `python-portability` matrix job runs on pre-floor Python, 3.7, 3.8, or 3.9
- WHEN the job installs repo dev requirements and runs command-plane readiness checks
- THEN dependency resolution MUST NOT request packages whose declared Python support excludes the
  active interpreter
- AND readiness checks MUST NOT require those incompatible host-only tools in that lane
- AND policy modules that expose lazy TOML-backed attributes MUST prebind default attributes through
  the shared helper so import-time consumers do not depend on module-level fallback behavior

#### Scenario: command planning does not require Node

- GIVEN a Python portability lane imports docs planning code without Node or `npx` on `PATH`
- WHEN a test builds markdown command plans without executing markdownlint
- THEN the planning operation MUST return a deterministic command payload
- AND it MUST NOT terminate the Python process due to missing Node tooling

#### Scenario: runtime residue is excluded from source-boundary scans

- GIVEN a pytest-xdist portability run creates temporary directories under `var/`
- WHEN source-boundary tests scan repository Python files
- THEN the tests MUST exclude runtime residue directories
- AND concurrent cleanup of pytest temporary directories MUST NOT fail the source-boundary scan

#### Scenario: optional service imports are tested through lazy boundaries

- GIVEN a Python portability lane imports a service module whose web framework dependency is
  optional
- WHEN tests simulate the missing optional dependency
- THEN the tests MUST patch a repo-owned lazy import boundary
- AND they MUST NOT depend on incidental module-level imports such as `importlib`
- AND the module import MUST still succeed when the optional dependency is unavailable

### Requirement: Emulator Bootstrap Warnings Are Owned Or Classified

Local emulator proof lanes MUST make repo-owned bootstrap warnings actionable before remote
publication, and MUST NOT hide command failures while suppressing known legacy-tool noise.

#### Scenario: legacy pip root warning is handled without masking failures

- GIVEN a GitLab local or hosted pre-floor Python lane upgrades or installs packages as root
- AND the active pip does not support `--root-user-action=ignore`
- WHEN the CI bootstrap invokes pip through the repo-owned install wrapper
- THEN the known pip root-user warning line MUST NOT remain as unclassified proof-lane noise
- AND non-root-warning stderr MUST still be emitted
- AND the wrapper MUST return pip's original exit code

#### Scenario: empty cache directories do not produce repo-owned warnings

- GIVEN a hosted GitLab job starts with empty pip and uv cache directories
- WHEN the CI bootstrap prepares repo-local cache paths
- THEN the bootstrap MUST seed those cache directories before GitLab cache upload
- AND the job MUST NOT emit repo-owned `no matching files` warnings for those cache paths

#### Scenario: old Git apply options are detected before handoff fails

- GIVEN a hosted or container Git binary does not support `git apply --allow-empty`
- WHEN task handoff applies a patch payload
- THEN the runtime MUST retry with the older supported option set
- AND the fallback MUST be covered by unit tests rather than patched at the caller

#### Scenario: stale worktree metadata is normalized before closeout audit

- GIVEN `git worktree list` references a worktree path that no longer exists
- WHEN closeout or primary-worktree status resolves task worktrees
- THEN the missing path MUST be classified as prunable or ref-only without running git commands in
  the missing directory

### Requirement: Hook Branch Cleanup Parses Git Status Markers

Local hook branch cleanup MUST parse Git branch-list status markers before evaluating protected
branches or deletion candidates, so branches checked out by another worktree cannot produce false
branch names or warning noise.

#### Scenario: linked worktree marker is not a branch name

- GIVEN `git branch --merged` reports a protected branch with Git's `+` linked-worktree marker
- WHEN post-rewrite or post-merge branch cleanup evaluates merged local branches
- THEN the cleanup MUST strip the marker before comparing protected branch names
- AND protected branch comparison MUST use the normalized branch name
- AND it MUST NOT attempt to delete a branch named with the marker prefix
