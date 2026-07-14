## MODIFIED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted Python portability lanes MUST bootstrap and execute with dependencies and planning behavior
that are compatible with the active matrix interpreter, and MUST reserve host-only tool failures for
the proof lanes that actually execute those tools. Hosted and local CI portability matrices MUST
cover every active Python minor from `tool.di_effect.python.min` through
`tool.di_effect.python.max`.

#### Scenario: portability matrices include the active maximum Python version

- GIVEN `pyproject.toml` declares `tool.di_effect.python.min = "3.12"`
- AND it declares `tool.di_effect.python.max = "3.14"`
- WHEN hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrix surfaces are evaluated
- THEN every portability matrix MUST include Python 3.12, Python 3.13, and Python 3.14
- AND the matrix coverage check MUST derive the expected versions from the repository Python policy
  rather than a second hand-maintained list

#### Scenario: retired Python lanes do not define active host-only dev tools

- GIVEN a historical hosted GitLab `python-portability` matrix job targets a retired runtime floor
  interpreter
- WHEN the job installs repo dev requirements and runs command-plane readiness checks
- THEN dependency resolution MUST NOT request packages whose declared Python support excludes the
  active interpreter
- AND readiness checks MUST NOT require those incompatible host-only tools in that lane
- AND policy modules that expose lazy TOML-backed attributes MUST prebind default attributes through
  the shared helper so import-time consumers do not depend on module-level fallback behavior
