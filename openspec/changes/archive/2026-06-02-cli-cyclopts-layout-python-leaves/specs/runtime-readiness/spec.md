## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts layout Python leaves preserve layout gate behavior

- GIVEN Typer remains the active root command-plane framework
- AND `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.layout.governed-python`, `repo.check.layout.python-blank-lines`, and
  `repo.check.layout.package-pyproject` are migrated to `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND each migrated command MUST keep its prior public `di-effect repo check layout ...` path
- AND `governed-python` MUST preserve changed-scope resolution and module-layout coverage detection
  through the existing package module
- AND `python-blank-lines` MUST preserve changed-scope resolution, explicit path selection, and
  consecutive blank-line issue rendering through the existing package module
- AND `package-pyproject` MUST preserve `--package` and `-p` selection behavior through the existing
  package module
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, help-contract, smoke, and focused callback tests MUST prove the
  migrated commands without adding a new executable surface
