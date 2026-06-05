# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Canonical Host Env Readiness Requires Import-Ready Locked Requirements

Canonical host-env readiness surfaces MUST treat the pixi interpreter and the locked dev
requirements as one readiness boundary for repo command-plane startup.

#### Scenario: dev-toolchain pydoclint probe prepares overlapping parser distributions before import

- GIVEN the locked dev requirements install both `docstring-parser` and `docstring-parser-fork`
- AND those distributions may materialize a mixed top-level `docstring_parser` package depending on
  installer order
- AND package initialization may import a fork-style parser module before `docstring_parser.common`
  has been patched
- WHEN `di-effect repo check runtime dev-toolchain` evaluates pydoclint command-plane compatibility
- THEN the repo-owned docstring-parser compatibility adapter MUST prepare the active
  `docstring_parser.common` module before importing pydoclint modules
- AND the prepared module MUST expose the fork parser symbols needed by pydoclint, including
  `ATTR_KEYWORDS`, `DocstringAttr`, and `DocstringYields`
- AND fork-style yield metadata construction with `yield_name` MUST be accepted
- AND existing fork-style `DocstringYields` metadata that is not a `DocstringReturns` subclass MUST
  remain visible through normalized `many_yields`
- AND the dev-toolchain check MUST report the interpreter ready when the locked requirements are
  otherwise installed and import-ready

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: Cyclopts dependency preserves Python quality tooling

- GIVEN the Cyclopts pilot adds the official `docstring-parser` distribution to the dev toolchain
- WHEN `di-effect repo check quality pydoclint` runs through the repo-owned wrapper
- THEN pydoclint MUST install the shared docstring-parser compatibility boundary before importing
  upstream pydoclint modules
- AND the compatibility MUST NOT patch global Python startup
- AND the compatibility MUST be proven by focused runner tests and the fast policy pydoclint gate

#### Scenario: Cyclopts dependency preserves pydoclint parser compatibility

- GIVEN the Cyclopts pilot adds the official `docstring-parser` distribution to the dev toolchain
- AND the active parser surface already exposes a `many_yields` property
- WHEN `di-effect repo check quality pydoclint` runs through the repo-owned wrapper
- THEN the shared docstring-parser compatibility boundary MUST verify that `many_yields` projects
  generator returns before accepting the existing property
- AND incompatible existing yield properties MUST be replaced before upstream pydoclint imports
- AND wrapper tests MUST assert the repo-owned docstring-parser runtime adapter rather than the
  upstream `pydoclint.main` module
- AND the compatibility MUST NOT patch global Python startup

#### Scenario: Hosted command-plane import readiness catches docstring-parser conflicts early

- GIVEN the hosted Python portability lane installs both Cyclopts and pydoclint dependencies
- AND those dependencies may resolve different distributions that share the `docstring_parser`
  import package
- WHEN runtime readiness or focused command-plane tests evaluate the command help surface
- THEN the repo-owned docstring-parser compatibility boundary MUST make pydoclint imports succeed
  with the official `docstring-parser` package installed
- AND delegated Cyclopts command-plane execution MUST install that compatibility before invoking app
  help or callback parsing
- AND the proof MUST cover the root command help path that loads command-plane registry entries
- AND the failure MUST be reproducible by a focused test before the broad hosted portability sweep
  is treated as the first detection point
