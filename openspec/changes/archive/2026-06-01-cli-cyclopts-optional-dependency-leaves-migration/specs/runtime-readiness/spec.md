## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts optional dependency policy leaves preserve optionality validation

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.dependencies.optional-extras` and `repo.check.dependencies.optional-usage` are
  migrated to `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND both commands MUST remain read-only policy checks over tracked package optional dependency
  metadata and source usage
- AND optional group MECE validation, `all` extra alignment, optional usage scanning, mismatch
  rendering, hint text, and success/failure exit behavior MUST remain stable
- AND `optional-extras` MUST retain its `--root` override while applying config/env defaults through
  the governed Cyclopts prepared-callback helper
- AND `optional-usage` MUST retain its `--verbose` option while applying config/env defaults through
  the governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated commands
  without adding a new executable surface
