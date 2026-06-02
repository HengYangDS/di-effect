## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts boundary path leaf tests preserve wrapper/check split

- GIVEN `repo.check.boundaries.execution-surface-private-access` exposes `main` as a Cyclopts app
  entrypoint
- AND the semantic root issue-check declaration remains available as `_CHECK`
- WHEN focused tests patch collector behavior or root resolution for the path-scope regression
- THEN they MUST patch the semantic `_CHECK` declaration
- AND they MUST still invoke the public `main` entrypoint with positional path arguments
- AND they MUST prove those path arguments reach the existing execution-surface private-access
  collector adapter
- AND they MUST NOT require `main` to become a `RootIssueCheck` facade again
