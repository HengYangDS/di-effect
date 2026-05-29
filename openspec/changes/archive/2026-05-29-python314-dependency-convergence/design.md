# Design: Python 3.14 Dependency Convergence

## Decision

The active support contract is:

- runtime floor: Python 3.12
- default local command-plane interpreter: Python 3.12
- validated maximum: Python 3.14
- package marker: `>=3.12,<3.15`

The owner is `pyproject.toml [tool.di_effect.python]`. Human guidance, tox, hosted CI matrices,
local emulator matrices, generated requirements, and package metadata are projections from that
contract.

## Mechanism

- Keep dependency authority in package `pyproject.toml` files and root
  `tool.di_effect.dev_requirements`.
- Regenerate `.config/requirements/*.txt` through `di-effect repo requirements ...`.
- Regenerate `.config/requirements/*.lock` through
  `uv pip compile --python 3.12 --universal --no-strip-markers --upgrade ...`.
- Add tests that parse CI YAML surfaces and compare matrix versions with the policy-derived support
  window. This prevents future manual CI edits from silently dropping Python 3.14.

## Compatibility

Python 3.12 remains the command-plane default because the canonical pixi host environment is
`python = "3.12.*"`. Python 3.13 and 3.14 are proof lanes, not the default command-plane host
environment.

## Reuse

Reuse existing requirement generation, CI template sync, YAML parsing tests, tox matrix helpers, and
Python policy parsing. Do not add Renovate, Dependabot, OPA/Rego, a root `uv.lock`, or a second
dependency policy file.
