# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
through explicit repository-owned contracts before running policy, pre-commit, test, or secret
scanning gates.

#### Scenario: Docker CI gate resolves container-owned Python and formatter tools

- GIVEN the autonomy Docker `gate-ci` service starts from the repository gate image
- WHEN the service healthcheck or CI pipeline invokes `di-effect`
- THEN `DI_EFFECT_REPO_ROOT` MUST point at `/workspace`
- AND `DI_EFFECT_PYTHON` MUST resolve to the container Python interpreter
- AND the wrapper MUST accept that interpreter only because the Docker gate contract is active
- AND `taplo` and `shfmt` MUST be available in the gate image before pre-commit runs

#### Scenario: Docker CI gate projects linked worktree Git metadata

- GIVEN `/workspace` is a linked task worktree mounted into the autonomy Docker `gate-ci` service
- AND `/workspace/.git` points at a host gitdir unavailable at that absolute path inside the
  container
- WHEN the autonomy container bootstrap starts a CI child process
- THEN it MUST project the host worktree parent through the mounted host-worktree mirror so native
  Git discovery can resolve the `.git` file
- AND it MUST NOT rewrite the worktree `.git` file
- AND it MUST NOT leak global `GIT_DIR`, `GIT_WORK_TREE`, or `GIT_COMMON_DIR` into nested test
  repositories when path projection succeeds

#### Scenario: CI test workers are bounded explicitly

- GIVEN a Docker gate or hosted CI job runs `di-effect test run`
- WHEN the suite would otherwise inherit pyproject `-n auto`
- THEN CI configuration MUST set `DI_EFFECT_TEST_WORKERS` to an explicit bounded integer
- AND the test runner MUST use that value as the xdist worker count

#### Scenario: Local full CI matches hosted coverage-fail posture

- GIVEN hosted GitHub and GitLab test jobs generate coverage artifacts with
  `di-effect test run --no-cov-fail`
- WHEN local Docker gate runs `di-effect ci pipeline --mode full`
- THEN the full test stage MUST also pass `--no-cov-fail`
- AND coverage reports MUST still be generated for downstream coverage lanes
- AND repository-wide coverage fail-under MUST NOT be enforced by the general full-CI test stage
