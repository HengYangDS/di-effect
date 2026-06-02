## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts artifact-root policy leaf preserves root hygiene behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.artifacts.root` is migrated to `kind = "cyclopts_app"`
- THEN the command tool id MUST be present in the declared pilot command set
- AND the migrated command MUST keep its prior public `di-effect repo check artifacts root` path
- AND root-artifact collection, tracked-under-ignored auditing, transient root-pycache cleanup, and
  volatile host chat handoff index cleanup MUST remain owned by the existing package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, and smoke proof gates MUST prove the migrated
  command without adding a new executable surface
