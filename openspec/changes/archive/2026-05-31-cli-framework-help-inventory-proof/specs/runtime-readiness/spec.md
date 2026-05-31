# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts migration proof gates are command-plane bound

- GIVEN `.config/tooling/repo/cli_framework.toml` identifies Typer as the active CLI framework and
  Cyclopts as a benchmark-required candidate
- WHEN `di-effect repo check cli framework` evaluates CLI framework policy
- THEN the policy MUST declare structured Cyclopts migration proof gates for command inventory
  parity, help and exit-code parity, shell-completion parity, and benchmark evidence
- AND every proof gate tool id MUST resolve to a registered command-plane command
- AND the benchmark evidence gate MUST reference the Python portability authority as its evidence
  scope rather than declaring a separate Python-version list

#### Scenario: CI runtime policy composes CLI framework proof gates

- GIVEN the CI runtime policy check composes existing runtime decision owners
- WHEN `di-effect repo check config ci-runtime-policy` evaluates CLI framework replacement
  boundaries
- THEN it MUST reuse the structured CLI framework migration proof gate validation
- AND it MUST reject missing, renamed, or unregistered command-plane proof tools before merge
