## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: optional Pydantic boundary composes owner package, generated artifacts, and hosted smoke

- GIVEN the optional dependency policy declares Pydantic as an optional runtime integration
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN the configured owner package MUST keep Pydantic out of mandatory dependencies
- AND the configured owner package MUST expose the configured Pydantic extra with the configured
  Pydantic 2 floor
- AND generated optional Pydantic requirement artifacts MUST match the root optional requirement
  profile set
- AND every optional Pydantic lock MUST pin the configured Pydantic 2 runtime family, except for
  bounded policy-declared profile floor exceptions
- AND hosted GitLab and GitHub optional Pydantic smoke jobs MUST cover the same profile set as
  `pyproject.toml`
