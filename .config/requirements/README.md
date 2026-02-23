# Requirements Manifests

Generated dependency snapshots derived from `pyproject.toml`.

## Files

- `requirements-dev.txt`: dev requirements (RUN-61).
- `requirements-dev.lock`: dev lockfile (RUN-72).
- `requirements-optional-pydantic1.txt`: optional pydantic\<2 (RUN-63).
- `requirements-optional-pydantic1.lock`: optional pydantic\<2 lockfile (RUN-72).
- `requirements-optional-pydantic2.txt`: optional pydantic>=2 base (AI/LLM) (RUN-63).
- `requirements-optional-pydantic2.lock`: optional pydantic>=2 base lockfile (RUN-72).
- `requirements-optional-pydantic2-orchestration.txt`: airflow/dagster/prefect (RUN-63).
- `requirements-optional-pydantic2-orchestration.lock`: orchestration lockfile (RUN-72).
- `requirements-optional-pydantic2-governance.txt`: datahub (RUN-63).
- `requirements-optional-pydantic2-governance.lock`: governance lockfile (RUN-72).
- `requirements-optional-pydantic2-db.txt`: dolphindb (RUN-63).
- `requirements-optional-pydantic2-db.lock`: db lockfile (RUN-72).
- `requirements-optional-pydantic2-dataeng.txt`: soda (RUN-63).
- `requirements-optional-pydantic2-dataeng.lock`: dataeng lockfile (RUN-72).

---

## Generation

- `.txt` manifests are generated from `pyproject.toml` (RUN-61/RUN-63).
- `.lock` files are pinned with the repo lock tooling (RUN-72/RUN-73).

---

## Notes

- Optional splits are mutually exclusive; choose one per environment.
- Pydantic2 profiles are isolated to avoid dependency conflicts. Use the base file plus at most one
  profile per environment.
- Pydantic2 manifests include constraints from `tool.di_effect.optional_requirements_constraints`
  to keep dev tooling compatible (for example `markdown-it-py<4`, `packaging>=26`).
- The dataeng profile (soda) can require a Rust toolchain when `dask-sql` wheels are unavailable
  (for example, Windows + Python 3.12).
