## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts pilot command set changes include interface snapshot proof

- GIVEN `.config/tooling/repo/cli_framework.toml` changes the bounded Cyclopts pilot command set
- WHEN maintainers validate the CLI framework migration proof
- THEN the validation scope MUST include the policy loader default snapshot for
  `CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS`
- AND it MUST include the CLI framework interface snapshot that proves the interface check consumes
  the same pilot command tuple
- AND it MUST include command-plane Cyclopts pilot registration tests for the migrated command
- AND pre-push changed tests MUST reject stale interface expectations before remote publication
