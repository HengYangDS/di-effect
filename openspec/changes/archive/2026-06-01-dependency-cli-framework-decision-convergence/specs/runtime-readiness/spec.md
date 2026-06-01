# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: pydantic optionality promotion gates are structured

- GIVEN `.config/tooling/repo/optional_dependencies.toml` keeps Pydantic optional for
  runtime-present validation
- WHEN optional dependency policy is checked
- THEN the policy MUST declare structured promotion proof gates for core invariants, import
  baseline, and dependency impact benchmarking
- AND each gate MUST declare coverage tokens, command-plane tool ids, and an evidence scope
- AND every declared tool id MUST resolve to a registered command-plane command
- AND Pydantic MUST NOT become mandatory until those promotion gates provide passing evidence
