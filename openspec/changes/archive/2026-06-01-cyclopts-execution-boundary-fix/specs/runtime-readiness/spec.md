## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts pydoclint runner avoids repo-owned module execution

- GIVEN the Cyclopts pilot uses a repo-owned pydoclint compatibility runner
- WHEN the package-owned pydoclint wrapper launches that runner in a subprocess
- THEN the subprocess command MUST NOT invoke the runner as a repo-owned `python -m` module target
- AND runner guidance strings MUST NOT document repo-owned `python -m` invocation
- AND execution-boundary checks MUST remain clean for the runner callsite
- AND the runner MUST remain internal to `di-effect repo check quality pydoclint`
