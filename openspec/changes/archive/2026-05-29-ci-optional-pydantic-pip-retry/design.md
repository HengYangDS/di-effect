# Design: CI Optional Pydantic Pip Retry

## Decision

Keep `tests-pydantic` as an isolated venv smoke lane, but route every pip install in that script
through a small bounded retry helper.

## Mechanism

The helper retries the exact pip command up to `DI_EFFECT_CI_PIP_INSTALL_ATTEMPTS`, defaulting to
four attempts with a short delay. This covers pip upgrade, smoke test tool install, lockfile
install, and editable package installs.

The retry is local to the optional pydantic smoke script because the failure surface is inside the
venv, not in global CI bootstrap. The script still runs `pip check`, verifies pydantic major 2, and
executes the same focused tests.

## Reuse

Reuse the existing script, lockfiles, hosted CI jobs, and tests. Do not add a new package installer
framework or change the optional dependency authority.
