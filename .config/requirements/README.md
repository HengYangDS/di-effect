# Requirements Manifests

Generated dependency snapshots derived from [`pyproject.toml`](../../pyproject.toml), plus tracked
CI-only constraint overlays when hosted lanes need a narrower bootstrap contract than the general
development manifest.

---

## Role

- **Role**: Generated outputs (do not edit by hand).
- **Consumers**:
  [Environment Setup](../../docs/guides/reference/runbook-registry.md#environment-setup)
  ([ENV-03](../../docs/guides/reference/runbook-registry.md),
  [ENV-04](../../docs/guides/reference/runbook-registry.md),
  [ENV-17](../../docs/guides/reference/runbook-registry.md),
  [ENV-18](../../docs/guides/reference/runbook-registry.md))

  - CI install steps.

---

## Files

- [`requirements-dev.txt`](requirements-dev.txt): dev requirements
  ([RUN-61](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-dev.lock`](requirements-dev.lock): dev lockfile
  ([RUN-72][runbook-runbook-registry-justfile-and-ci]).
- [`requirements-optional-pydantic.txt`](requirements-optional-pydantic.txt): optional pydantic base
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic.lock`](requirements-optional-pydantic.lock): optional pydantic
  base lockfile ([RUN-72][runbook-runbook-registry-justfile-and-ci]).
- [`requirements-optional-pydantic-orchestration.txt`][guide-requirements-optional-pydantic-orchestration]:
  airflow/dagster/prefect
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-orchestration.lock`][guide-requirements-optional-pydantic-orchestration-3]:
  orchestration lockfile ([RUN-72][runbook-runbook-registry-justfile-and-ci]).
- [`requirements-optional-pydantic-governance.txt`][guide-requirements-optional-pydantic-governance]:
  datahub ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-governance.lock`][guide-requirements-optional-pydantic-governance-3]:
  governance lockfile ([RUN-72][runbook-runbook-registry-justfile-and-ci]).
- [`requirements-optional-pydantic-db.txt`](requirements-optional-pydantic-db.txt): dolphindb
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-db.lock`](requirements-optional-pydantic-db.lock): db lockfile
  ([RUN-72][runbook-runbook-registry-justfile-and-ci]).
- [`requirements-optional-pydantic-dataeng.txt`](requirements-optional-pydantic-dataeng.txt): soda
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-dataeng.lock`][guide-requirements-optional-pydantic-dataeng]:
  dataeng lockfile ([RUN-72][runbook-runbook-registry-justfile-and-ci]).

---

## Generation

- `.txt` manifests are generated from [`pyproject.toml`](../../pyproject.toml)
  ([RUN-61](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync),
  [RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- `.lock` files are pinned with the repo lock tooling
  ([RUN-72][runbook-runbook-registry-justfile-and-ci],
  [RUN-73][runbook-runbook-registry-justfile-and-ci]).
- Lock compilation uses `uv pip compile --universal --no-strip-markers` to keep a single lock
  portable across Windows/Linux/macOS while preserving platform markers.

---

## Notes

- Optional profiles are mutually exclusive; choose one per environment.
- Pydantic profiles are isolated to avoid dependency conflicts. Use the base file plus at most one
  profile per environment.
- Pydantic manifests include constraints from [`pyproject.toml`](../../pyproject.toml)
  (`tool.di_effect.optional_requirements_constraints`) to keep dev tooling compatible (for example
  `packaging>=25,<26`).
- The dataeng profile is generated for the active Python 3.12 epoch and includes the `soda` extra in
  the default manifest and lock.

[guide-requirements-optional-pydantic-dataeng]: requirements-optional-pydantic-dataeng.lock
[guide-requirements-optional-pydantic-governance]: requirements-optional-pydantic-governance.txt
[guide-requirements-optional-pydantic-governance-3]: requirements-optional-pydantic-governance.lock
[guide-requirements-optional-pydantic-orchestration]: requirements-optional-pydantic-orchestration.txt
[guide-requirements-optional-pydantic-orchestration-3]: requirements-optional-pydantic-orchestration.lock
[runbook-runbook-registry-justfile-and-ci]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
