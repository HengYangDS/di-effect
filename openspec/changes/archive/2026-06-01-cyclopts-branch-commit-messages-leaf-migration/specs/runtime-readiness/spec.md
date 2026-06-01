## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts branch commit-message leaf preserves validation controls

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.branch.commit-messages` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect repo branch commit-messages`
  command path
- AND the retained `--range` option MUST apply config/env defaults through the governed Cyclopts
  prepared-callback helper
- AND explicit CLI tokens MUST continue to override config/env defaults
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface
