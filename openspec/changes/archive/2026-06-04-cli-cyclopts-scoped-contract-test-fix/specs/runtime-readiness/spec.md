## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts scoped-check migrations split public entrypoint proof from lifecycle proof

- GIVEN a scoped issue-check command migrates its public `main` to a Cyclopts app
- AND the command still delegates runtime behavior to a shared `ScopedIssueCheck` lifecycle
- WHEN focused tests validate the migrated command
- THEN legacy generic tests that require `main` itself to be a `ScopedIssueCheck` MUST no longer
  include that migrated command
- AND the command's semantic owner tests MUST prove the shared scoped lifecycle declaration remains
  present
- AND the command's semantic owner tests MUST prove the public Cyclopts entrypoint still passes
  changed-scope arguments into that lifecycle
