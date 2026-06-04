## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts Python quality wrappers preserve policy execution behavior

- GIVEN `.config/tooling/repo/cli_framework.toml` declares `repo.check.quality.ruff`,
  `repo.check.quality.ty`, `repo.check.quality.mypy`, `repo.check.quality.pydoclint`,
  `repo.check.quality.docstr-coverage`, and `repo.check.quality.docformatter` in the Cyclopts pilot
  command set
- AND the command registry binds those quality commands as `cyclopts_app`
- WHEN an operator runs any migrated Python quality wrapper through the command plane
- THEN the wrapper MUST parse through the governed Cyclopts helper contract
- AND it MUST preserve command-plane `--config`, `--config-section`, and `--log-json` controls
- AND wrappers with `--targets-file` MUST preserve scoped target-file expansion before invoking
  their existing runner
- AND `ruff` MUST preserve `check` and `format --check` behavior
- AND `ty` MUST preserve `--warn-only`, Python runtime support checks, and target batching
- AND `mypy` MUST preserve `--daemon` and `--no-daemon` behavior, cache behavior, and Python target
  resolution
- AND `pydoclint` MUST preserve `--explain-policy`, scope validation, and cache behavior
- AND `docstr-coverage` MUST preserve `--docstr-config`, `--output`, `--explain-policy`, scope
  validation, and cache behavior
- AND `docformatter` MUST preserve Python 3.14 skip behavior and option-like tail forwarding
- AND CLI framework checks, help-contract checks, smoke checks, and focused runtime tests MUST
  reject mismatches between the registry, pilot authority, parser contract, and runtime behavior
