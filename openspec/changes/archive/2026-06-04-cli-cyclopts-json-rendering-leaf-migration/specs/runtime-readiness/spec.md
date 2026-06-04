## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: JSON-rendering quality check migrates as a bounded Cyclopts leaf

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.check.quality.json-rendering` in
  the Cyclopts pilot command set
- AND the command registry binds `repo.check.quality.json-rendering` as `cyclopts_app`
- WHEN an operator runs `di-effect repo check quality json-rendering`
- THEN the command MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve `--changed-only`, `--base`, `--head`, `--targets-file`, and positional scoped
  path behavior
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND it MUST evaluate the canonical JSON-rendering collector through the shared scoped issue-check
  lifecycle so fingerprint cache, repo-state cache, issue report, and hint text ownership remain
  shared
- AND CLI framework checks, config checks, help-contract checks, smoke checks, and focused runtime
  tests MUST reject mismatches between the registry, pilot authority, parser contract, and runtime
  behavior
