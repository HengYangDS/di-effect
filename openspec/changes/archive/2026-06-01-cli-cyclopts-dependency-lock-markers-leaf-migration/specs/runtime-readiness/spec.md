## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts dependency lock-markers policy leaf preserves platform marker validation

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.dependencies.lock-markers` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain a read-only policy check over tracked requirements lock files
- AND platform-specific dependency entries without markers or with wrong marker tokens MUST continue
  to be reported through the existing lock-platform-marker issue outcome
- AND ignored lock-file lines, non-platform-specific packages, hint text, usage text, and issue
  wording MUST remain stable
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated command
  without adding a new executable surface
