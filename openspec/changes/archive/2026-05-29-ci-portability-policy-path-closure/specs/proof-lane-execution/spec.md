## MODIFIED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted and local Python portability proof lanes MUST remain stable across the active Python support
window and MUST use canonical repository policy paths when testing portability policy-source
exceptions.

#### Scenario: retired Python lanes do not define active host-only dev tools

- GIVEN a historical hosted GitLab `python-portability` matrix job targets a retired runtime floor
  interpreter
- WHEN the job installs repo dev requirements and runs command-plane readiness checks
- THEN dependency resolution MUST NOT request packages whose declared Python support excludes the
  active interpreter
- AND readiness checks MUST NOT require those incompatible host-only tools in that lane
- AND policy modules that expose lazy TOML-backed attributes MUST prebind default attributes through
  the shared helper so import-time consumers do not depend on module-level fallback behavior

#### Scenario: command planning does not require Node

- GIVEN a Python portability lane imports docs planning code without Node or `npx` on `PATH`
- WHEN a test builds markdown command plans without executing markdownlint
- THEN the planning operation MUST return a deterministic command payload
- AND it MUST NOT terminate the Python process due to missing Node tooling

#### Scenario: runtime residue is excluded from source-boundary scans

- GIVEN a pytest-xdist portability run creates temporary directories under `var/`
- WHEN source-boundary tests scan repository Python files
- THEN the tests MUST exclude runtime residue directories
- AND concurrent cleanup of pytest temporary directories MUST NOT fail the source-boundary scan

#### Scenario: optional service imports are tested through lazy boundaries

- GIVEN a Python portability lane imports a service module whose web framework dependency is
  optional
- WHEN tests simulate the missing optional dependency
- THEN the tests MUST patch a repo-owned lazy import boundary
- AND they MUST NOT depend on incidental module-level imports such as `importlib`
- AND the module import MUST still succeed when the optional dependency is unavailable

#### Scenario: portability matrices include the active maximum Python version

- GIVEN `pyproject.toml` declares `tool.di_effect.python.min = "3.12"`
- AND it declares `tool.di_effect.python.max = "3.14"`
- WHEN hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrix surfaces are evaluated
- THEN every portability matrix MUST include Python 3.12, Python 3.13, and Python 3.14
- AND the matrix coverage check MUST derive the expected versions from the repository Python policy
  rather than a second hand-maintained list

#### Scenario: portability policy source fixtures use the canonical policy path

- GIVEN a Python portability test proves absolute path tokens are allowed inside the policy source
- WHEN the test creates a synthetic cross-platform portability policy file
- THEN it MUST use `.config/ci/policies/cross-platform-portability.toml`
- AND hosted Python portability matrix jobs MUST NOT depend on the retired flat
  `.config/ci/cross-platform-portability.toml` path

#### Scenario: doctor command selection accepts structural Typer groups

- GIVEN the active Typer version emits a command group with a `commands` mapping
- AND the object is not a concrete `click.Group` instance
- WHEN doctor command selection resolves the default command or a named child command
- THEN it MUST treat the object as a command group
- AND it MUST preserve the same multiple-command and unknown-command diagnostics
