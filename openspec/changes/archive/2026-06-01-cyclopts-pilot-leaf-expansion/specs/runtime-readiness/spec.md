## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts pilot expansion is policy-bound

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN a command-plane command is migrated to `kind = "cyclopts_app"`
- THEN that command tool id MUST be present in the declared Cyclopts pilot command set
- AND `di-effect repo check cli framework` MUST report any undeclared Cyclopts command-plane binding
  before merge
- AND any migrated Cyclopts command that exposes `--config`, `--config-section`, or `--log-json`
  MUST use the governed Cyclopts prepared-callback helper so file/env defaults do not override
  explicit CLI tokens
- AND `di-effect repo check cli config` MUST reject migrated Cyclopts config surfaces that bypass
  that helper contract
- AND `di-effect repo check cli help-contract` MUST keep the migrated command's public help
  semantics synchronized with the tracked help lock
- AND `di-effect repo check cli smoke` MUST remain the public command behavior proof for the
  migrated leaf command
