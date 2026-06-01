## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts dependency preserves pydoclint parser compatibility

- GIVEN the Cyclopts pilot adds the official `docstring-parser` distribution to the dev toolchain
- AND the active parser surface already exposes a `many_yields` property
- WHEN `di-effect repo check quality pydoclint` runs through the repo-owned wrapper
- THEN the pydoclint compatibility runner MUST verify that `many_yields` projects generator returns
  before accepting the existing property
- AND incompatible existing yield properties MUST be replaced inside the pydoclint subprocess
- AND wrapper tests MUST assert the repo-owned pydoclint runner module rather than the upstream
  `pydoclint.main` module
- AND the compatibility MUST NOT patch global Python startup
