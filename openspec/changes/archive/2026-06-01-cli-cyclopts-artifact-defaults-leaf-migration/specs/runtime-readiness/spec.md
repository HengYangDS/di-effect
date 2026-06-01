## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts artifact-defaults policy leaf preserves check behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.artifacts.defaults` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over artifact-default target policies
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface
