## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts OpenSpec diff and delta leaves preserve validation behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.openspec.check.live-spec-diff` and
  `repo.openspec.check.spec-deltas` in the Cyclopts pilot command set
- AND the command registry binds both OpenSpec check commands as `cyclopts_app`
- WHEN an operator runs `di-effect repo openspec check live-spec-diff` or
  `di-effect repo openspec check spec-deltas`
- THEN each command MUST parse through the governed Cyclopts helper contract
- AND each command MUST preserve command-plane `--config`, `--config-section`, and `--log-json`
  controls
- AND each command MUST forward those controls through the existing OpenSpec host-env reexec helper
- AND `live-spec-diff` MUST preserve no-change skip behavior, live spec scope checks, and explicit
  removal or rename delta handling
- AND `spec-deltas` MUST preserve no-change skip behavior, no-code skip behavior, changed-surface
  aggregation, missing-delta failures, and validation failure reporting
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior
