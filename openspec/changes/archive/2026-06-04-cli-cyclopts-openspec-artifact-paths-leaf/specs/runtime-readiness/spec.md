## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts OpenSpec artifact-path leaf preserves cache-backed gate behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.openspec.check.artifact-paths` in
  the Cyclopts pilot command set
- AND the command registry binds `repo.openspec.check.artifact-paths` as `cyclopts_app`
- WHEN an operator runs `di-effect repo openspec check artifact-paths`
- THEN the command MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND it MUST forward those controls through the existing OpenSpec host-env reexec helper
- AND it MUST preserve the existing artifact-path inspection, fingerprint cache, issue report, and
  hint text behavior
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior

#### Scenario: Cyclopts pilot expansion uses the command-plane reader as closure authority

- GIVEN the bounded Cyclopts pilot command set is the policy authority for migrated leaf commands
- WHEN maintainers expand the pilot set
- THEN they MUST validate the pilot set through the repository CLI framework checker
- AND they MUST NOT classify pilot entries with ad hoc path-derived catalog scripts
- AND CLI framework policy snapshots MUST prove the expanded pilot set matches the command-plane
  reader's live Cyclopts bindings
