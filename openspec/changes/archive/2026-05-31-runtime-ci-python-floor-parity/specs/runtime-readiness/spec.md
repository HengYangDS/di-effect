## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: active runtime guidance treats CI matrices as projections

- GIVEN active runtime guidance in accepted ADRs, rules, runbooks, onboarding docs, active guides,
  active planning docs, host projections, or CI README surfaces mentions Python runtime
  compatibility
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN the guidance MUST treat `.config/tooling/repo/python_portability_authority.toml` as the
  Python runtime and portability-lane authority
- AND it MUST NOT name `tox.ini`, hosted CI matrices, or local emulator matrices as the Python or CI
  matrix SSOT
- AND accepted ADR compatibility blocks that mention the active Python runtime MUST link to the
  Python portability authority
- AND active Ruff or runbook guidance MUST NOT carry retired `Python 3.7+` runtime-floor notes
- AND archived history, generated docs, dependency-version examples, and release notes MAY retain
  historical Python-version evidence without redefining the active runtime contract
