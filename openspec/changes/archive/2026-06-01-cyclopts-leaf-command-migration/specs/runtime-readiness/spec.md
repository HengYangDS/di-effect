## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts replacement supports a bounded leaf pilot

- GIVEN Typer remains the active root command-plane framework
- WHEN CLI framework policy is loaded
- THEN the policy MUST identify Cyclopts as the global replacement candidate with benchmark-required
  status
- AND it MAY declare a bounded set of Cyclopts pilot command tool ids
- AND every command-plane entry using `cyclopts_app` MUST match the declared pilot command set
- AND undeclared Cyclopts command-plane bindings MUST be reported before merge
- AND global replacement MUST still require command inventory parity, help/completion/exit-code
  parity, and benchmark evidence across supported Python minors

#### Scenario: Cyclopts pilot command uses command-plane proof gates

- GIVEN a command-plane entry is declared as a Cyclopts pilot command
- WHEN CLI framework gates run
- THEN `di-effect repo check cli framework` MUST validate that the pilot tool id resolves to a
  registered command-plane command with `kind = "cyclopts_app"`
- AND `di-effect repo check cli help-contract` and `di-effect repo check cli smoke` MUST remain the
  public behavior proof for the pilot command
- AND the command MUST NOT require a new public root executable outside the `di-effect` command
  plane

#### Scenario: Cyclopts dependency preserves Python quality tooling

- GIVEN the Cyclopts pilot adds the official `docstring-parser` distribution to the dev toolchain
- WHEN `di-effect repo check quality pydoclint` runs through the repo-owned wrapper
- THEN pydoclint MUST run through a contained compatibility runner for its parser-fork yield API
- AND the compatibility MUST NOT patch global Python startup
- AND the compatibility MUST be proven by focused runner tests and the fast policy pydoclint gate
