# Requirements Manifests

Generated dependency snapshots derived from `pyproject.toml`.

## Files

- `requirements-dev.txt`: dev requirements (RUN-61).
- `requirements-dev.lock`: dev lockfile (RUN-72).
- `requirements-optional-pydantic1.txt`: optional pydantic\<2 (RUN-63).
- `requirements-optional-pydantic1.lock`: optional pydantic\<2 lockfile (RUN-72).
- `requirements-optional-pydantic2.txt`: optional pydantic>=2 (RUN-63).
- `requirements-optional-pydantic2.lock`: optional pydantic>=2 lockfile (RUN-72).

---

## Notes

- Optional lists are generated from project optional-dependencies.
- Lockfiles are produced with the repo lock tooling (RUN-72/RUN-73).
