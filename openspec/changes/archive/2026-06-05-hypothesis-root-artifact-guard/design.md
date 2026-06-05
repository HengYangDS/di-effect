# Design: Hypothesis Root Artifact Guard

---

## Context

The repo already has two downstream protections:

- `apply_pythonpath()` injects `HYPOTHESIS_STORAGE_DIRECTORY` for command-owned child processes.
- `tests/conftest.py` registers a Hypothesis profile using `var/cache/hypothesis`.

Those protections are too late for Python processes that import Hypothesis before the test runner or
pytest configuration executes. Local Python startup also does not reliably auto-import the repo-root
`sitecustomize.py`, so the public launcher must set the environment directly.

## Decision

Set `HYPOTHESIS_STORAGE_DIRECTORY` in `./di-effect` before any import-readiness probe runs. The
launcher overrides only missing storage values or default `.hypothesis` locations, matching the
existing Python-side `needs_hypothesis_storage_override()` behavior.

## Alternatives Rejected

- Deleting `.hypothesis` before push: rejected because changed tests can recreate it.
- Allowing `.hypothesis` in root artifact policy: rejected because root artifact policy
  intentionally routes generated state under `var/`.
- Relying only on `sitecustomize.py`: rejected because direct repo Python startup did not load it in
  the observed host environment.
