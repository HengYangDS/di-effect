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
- THEN the repo-owned pydoclint compatibility adapter MUST prepare the active
  `docstring_parser.common` module before importing pydoclint modules
- AND the prepared module MUST expose the fork parser symbols needed by pydoclint, including
  `ATTR_KEYWORDS`, `DocstringAttr`, and `DocstringYields`
- AND fork-style yield metadata construction with `yield_name` MUST be accepted
- AND existing fork-style `DocstringYields` metadata that is not a `DocstringReturns` subclass MUST
  remain visible through normalized `many_yields`
- AND the dev-toolchain check MUST report the interpreter ready when the locked requirements are
  otherwise installed and import-ready
