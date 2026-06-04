## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts CLI framework self-check leaf preserves migration governance

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.cli.framework` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only self-check over CLI framework policy, command-plane
  binding kind, and migration proof-gate structure
- AND repeated `--path` inputs plus optional `--root` inputs MUST apply config/env defaults through
  the governed Cyclopts prepared-callback helper
- AND explicit CLI tokens MUST continue to override config/env defaults
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface
