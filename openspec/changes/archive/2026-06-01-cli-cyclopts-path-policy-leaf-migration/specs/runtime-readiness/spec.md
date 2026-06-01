## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts path policy leaves preserve delegated path governance checks

- GIVEN `.config/tooling/repo/cli_framework.toml` declares a bounded Cyclopts pilot command set
- WHEN `repo.check.paths.glob-selectors` and `repo.check.paths.resolution-wrappers` are migrated to
  `kind = "cyclopts_app"`
- THEN each command tool id MUST be present in the declared pilot command set
- AND both commands MUST remain read-only policy checks over the existing path-governance surfaces
- AND path-glob selector issues MUST continue to be collected through the existing
  `collect_path_glob_selector_issues` helper
- AND path-resolution wrapper issues MUST continue to be collected through the existing
  `collect_path_resolution_wrapper_issues` helper
- AND hint text, usage text, issue rendering, and success/failure exit behavior MUST remain stable
- AND shared `--config`, `--config-section`, and `--log-json` controls MUST be applied through the
  governed Cyclopts prepared-callback helper
- AND command registry, root-help, and help-contract proof gates MUST prove the migrated commands
  without adding a new executable surface
