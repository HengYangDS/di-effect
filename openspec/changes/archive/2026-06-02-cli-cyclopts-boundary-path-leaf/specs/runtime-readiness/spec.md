## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts boundary path leaf preserves positional scope behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.boundaries.execution-surface-private-access` is migrated to
  `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the command MUST keep its prior public
  `di-effect repo check boundaries execution-surface-private-access [PATH ...]` path
- AND positional `PATH ...` arguments MUST be passed to the existing root issue-check behavior
  without being rewritten by config/env defaults
- AND execution-surface private-access issue collection MUST remain in the existing package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, smoke, and focused positional callback tests MUST
  prove the migrated command without adding a new executable surface
