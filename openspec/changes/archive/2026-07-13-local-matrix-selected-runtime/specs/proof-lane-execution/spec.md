# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted Python portability lanes MUST bootstrap and execute with dependencies and planning behavior
that match the proof lanes that actually execute those tools. Hosted and local CI portability
matrices MUST derive their Python lane set from the runtime lanes declared by
`.config/tooling/repo/python_portability_authority.toml`. Local matrix child processes MUST execute
the canonical `di-effect test run` command-plane surface under their selected interpreter.

#### Scenario: retired Python lanes do not define active host-only dev tools

- GIVEN a historical hosted GitLab `python-portability` matrix job targets a removed runtime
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

#### Scenario: doctor command selection accepts structural Typer groups

- GIVEN the active Typer version emits a command group with a `commands` mapping
- AND the object is not a concrete `click.Group` instance
- WHEN doctor command selection resolves the default command or a named child command
- THEN it MUST treat the object as a command group
- AND it MUST preserve the same multiple-command and unknown-command diagnostics

#### Scenario: portability policy source fixtures use the canonical policy path

- GIVEN a Python portability test proves absolute path tokens are allowed inside the policy source
- WHEN the test creates a synthetic cross-platform portability policy file
- THEN it MUST use `.config/ci/policies/cross-platform-portability.toml`
- AND hosted Python portability matrix jobs MUST NOT depend on the retired flat
  `.config/ci/cross-platform-portability.toml` path

#### Scenario: Python 3.14 excludes disabled docformatter transitive dependencies

- GIVEN the repo-owned docformatter command skips execution on Python 3.14 and newer
- WHEN the canonical dev requirements and lock are generated
- THEN `docformatter` MUST be marked for Python `>=3.12,<3.14`
- AND its `untokenize` transitive dependency MUST be excluded from Python 3.14 installation
- AND Python 3.14 portability lanes MUST NOT need to build `untokenize`

#### Scenario: portability matrices include exactly the authority-declared Python versions

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares portability lanes Python
  3.12, Python 3.13, and Python 3.14
- WHEN hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrix jobs are evaluated
- THEN every portability matrix MUST include exactly Python 3.12, Python 3.13, and Python 3.14
- AND no non-portability default job MAY use Python 3.13 or Python 3.14 as its default runtime

#### Scenario: local matrix binds each selected interpreter through the command plane

- GIVEN di-effect test matrix resolves a selected Python executable for one portability lane
- WHEN it invokes the canonical di-effect test run command-plane surface
- THEN the child environment MUST bind DI_EFFECT_PYTHON to that selected executable
- AND it MUST set DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1 only for the bounded matrix child process
- AND the child test run MUST execute under the selected interpreter rather than the canonical host
  wrapper interpreter
