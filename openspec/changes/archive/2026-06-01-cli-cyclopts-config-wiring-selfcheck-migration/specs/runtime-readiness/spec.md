## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts CLI config self-check leaf preserves config wiring enforcement

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.cli.config` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only self-check over command-plane config wiring sources
- AND fingerprint/cache-backed issue-check behavior MUST remain owned by the existing policy helpers
- AND the migrated self-check MUST satisfy the same governed Cyclopts prepared-callback helper
  contract that it enforces for other migrated commands
- AND it MUST continue to reject migrated Cyclopts config surfaces that bypass the helper contract
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface
