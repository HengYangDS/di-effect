## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts changed-scope paths leaf preserves read-only projection behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.changed-scope.paths` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST remain read-only and continue to print only the bound changed-scope path
  projection
- AND `--match-regex` and `--require-bound` behavior MUST preserve the existing exit-code contract
- AND config/env defaults MUST be applied through the governed Cyclopts prepared-callback helper so
  explicit CLI tokens continue to win
- AND public help and smoke gates MUST prove the migrated command without adding a new executable
  surface
