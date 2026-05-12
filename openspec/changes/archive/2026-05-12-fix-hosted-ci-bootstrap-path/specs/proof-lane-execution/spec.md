# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: GitLab CI Bootstrap Uses Registered Stable Runtime State

GitLab hosted and local proof lanes MUST place command-plane bootstrap shims and downloaded helper
binaries under a registered stable runtime subject instead of disposable temp state.

#### Scenario: hosted policy re-enters the command plane after policy cleanup

- GIVEN a hosted GitLab `policy` job has completed `di-effect policy run`
- AND a subsequent script block invokes another `di-effect` command
- WHEN disposable temp state has been pruned or a shell retains a resolved command path
- THEN the `di-effect` command-plane bootstrap path MUST remain executable
- AND the bootstrap path MUST live under a registered stable runtime subject such as
  `var/tools/ci/bin`
- AND it MUST NOT depend on `var/tmp/ci/bin`

#### Scenario: direct hosted helper binaries use the same stable CI bin root

- GIVEN a hosted GitLab job downloads helper binaries such as `actionlint`, `taplo`, or `gitleaks`
- WHEN subsequent job steps invoke those helpers directly or through PATH
- THEN those helpers MUST be installed under the same stable CI bin root
- AND direct helper invocations MUST NOT use `var/tmp/ci/bin`

#### Scenario: local GitLab emulator fronts the hosted bootstrap contract

- GIVEN the local GitLab emulator materializes the fast CI job
- WHEN it prepares the `di-effect` command-plane bootstrap
- THEN it MUST use the same stable CI bin root as hosted GitLab
- AND changed-scope policy gates MUST fail before remote publication if that root is not registered
  in artifact policy
