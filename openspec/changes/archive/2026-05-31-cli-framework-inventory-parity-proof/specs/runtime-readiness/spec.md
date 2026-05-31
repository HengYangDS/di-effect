# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: CLI framework help parity uses a tracked semantic lock

- GIVEN `.config/tooling/repo/cli_framework.toml` identifies Typer as the active CLI framework and
  Cyclopts as a benchmark-required candidate
- WHEN `di-effect repo check cli framework` evaluates the help and exit-code parity proof gate
- THEN that proof gate MUST include both `repo.check.cli.smoke` and `repo.check.cli.help-contract`
- AND `di-effect repo check cli help-contract` MUST compare public command help exit codes, long
  options, short options, standalone `--version` advertisement, command identity, and source
  identity against a tracked lock
- AND the tracked lock MUST project from the command-plane inventory rather than redefining public
  command authority
