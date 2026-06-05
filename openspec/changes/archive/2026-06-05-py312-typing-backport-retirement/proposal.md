# Proposal: py312-typing-backport-retirement

---

## Why

Python 3.12 is the active runtime floor. Runtime packages and proof lanes no longer need
`typing-extensions` for typing surfaces that exist in stdlib `typing`, and preserving those imports
keeps a retired compatibility dependency in package metadata, Docker helpers, and portability
guidance.

This change retires the stale typing backport dependency where the active Python floor makes stdlib
typing authoritative.

---

## What Changes

In scope:

- Replace runtime imports of Python 3.12 stdlib typing surfaces from `typing_extensions` with
  `typing`.
- Remove `typing-extensions` package dependencies where no runtime import still needs the backport.
- Update package requirements projections, tox/Docker guidance, and portability documentation to
  reflect Python 3.12+ stdlib typing authority.
- Update proof-lane wording so branch publication blocks reintroduced backport imports when the
  stdlib surface is available.

Out of scope:

- Removing archived historical references to earlier Python compatibility contracts.
- Banning `typing_extensions` for future typing surfaces that are not available from the active
  Python runtime floor.
- Changing the active Python runtime floor or portability lane set.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=py312-typing-backport-retirement; reuse=extend; change=pre-push
  portability import proof must reject `typing_extensions` imports for typing surfaces already
  available from Python 3.12 stdlib `typing`; facet:surface=cli; facet:consumer=human

---

## Impact

- Affected code/config:

  - package `pyproject.toml` dependency projections
  - package `requirements.txt` projections
  - Python modules importing stdlib-available typing surfaces from `typing_extensions`
  - `tox.ini` and `tools/dagster/Dockerfile`
  - portability guidance and proof-lane OpenSpec text

- Validation:

  - `di-effect repo requirements dev --check`
  - `di-effect repo requirements optional-groups --check`
  - `di-effect repo package requirements --check`
  - `di-effect repo package layout pyproject --check`
  - `di-effect repo tool-stack sync-lists --check`
  - `PYTEST_ADDOPTS='--no-cov' pytest tests/unit/di_effect_tooling/repo/python_portability/imports`
  - `openspec validate --all`
