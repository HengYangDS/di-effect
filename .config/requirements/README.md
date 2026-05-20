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
- [`requirements-dev.lock`](requirements-dev.lock): dev lockfile ([RUN-72][ref-1]).
- [`requirements-optional-pydantic.txt`](requirements-optional-pydantic.txt): optional pydantic
  base
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic.lock`](requirements-optional-pydantic.lock): optional
  pydantic base lockfile ([RUN-72][ref-3]).
- [`requirements-optional-pydantic-orchestration.txt`][ref-4]: airflow/dagster/prefect
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-orchestration.lock`][ref-5]: orchestration lockfile
  ([RUN-72][ref-6]).
- [`requirements-optional-pydantic-governance.txt`][ref-7]: datahub
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-governance.lock`][ref-8]: governance lockfile ([RUN-72][ref-9]).
- [`requirements-optional-pydantic-db.txt`](requirements-optional-pydantic-db.txt): dolphindb
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-db.lock`](requirements-optional-pydantic-db.lock): db lockfile
  ([RUN-72][ref-10]).
- [`requirements-optional-pydantic-dataeng.txt`](requirements-optional-pydantic-dataeng.txt): soda
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic-dataeng.lock`][ref-11]: dataeng lockfile ([RUN-72][ref-12]).

---

## Generation

- `.txt` manifests are generated from [`pyproject.toml`](../../pyproject.toml)
  ([RUN-61](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync),
  [RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- `.lock` files are pinned with the repo lock tooling ([RUN-72][ref-13], [RUN-73][ref-14]).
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

[ref-1]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-10]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-11]: requirements-optional-pydantic-dataeng.lock
[ref-12]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-13]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-14]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-2]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-3]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-4]: requirements-optional-pydantic-orchestration.txt
[ref-5]: requirements-optional-pydantic-orchestration.lock
[ref-6]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-7]: requirements-optional-pydantic-governance.txt
[ref-8]: requirements-optional-pydantic-governance.lock
[ref-9]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
