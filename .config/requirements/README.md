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
- [`requirements-optional-pydantic1.txt`](requirements-optional-pydantic1.txt): optional pydantic\<2
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic1.lock`](requirements-optional-pydantic1.lock): optional
  pydantic\<2 lockfile ([RUN-72][ref-2]).
- [`requirements-optional-pydantic2.txt`](requirements-optional-pydantic2.txt): optional pydantic>=2
  base (AI/LLM)
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2.lock`](requirements-optional-pydantic2.lock): optional
  pydantic>=2 base lockfile ([RUN-72][ref-3]).
- [`requirements-optional-pydantic2-orchestration.txt`][ref-4]: airflow/dagster/prefect
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-orchestration.lock`][ref-5]: orchestration lockfile
  ([RUN-72][ref-6]).
- [`requirements-optional-pydantic2-governance.txt`][ref-7]: datahub
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-governance.lock`][ref-8]: governance lockfile ([RUN-72][ref-9]).
- [`requirements-optional-pydantic2-db.txt`](requirements-optional-pydantic2-db.txt): dolphindb
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-db.lock`](requirements-optional-pydantic2-db.lock): db lockfile
  ([RUN-72][ref-10]).
- [`requirements-optional-pydantic2-dataeng.txt`](requirements-optional-pydantic2-dataeng.txt): soda
  ([RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-dataeng.lock`][ref-11]: dataeng lockfile ([RUN-72][ref-12]).

---

## Generation

- `.txt` manifests are generated from [`pyproject.toml`](../../pyproject.toml)
  ([RUN-61](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync),
  [RUN-63](../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)).
- `requirements-gitlab-python-compat-aarch64.txt` is a tracked CI bootstrap overlay, not a generated
  manifest, because it constrains only the hosted GitLab arm64 legacy compat lanes.
- `.lock` files are pinned with the repo lock tooling ([RUN-72][ref-13], [RUN-73][ref-14]).
- Lock compilation uses `uv pip compile --universal --no-strip-markers` to keep a single lock
  portable across Windows/Linux/macOS while preserving platform markers.

---

## Notes

- Optional splits are mutually exclusive; choose one per environment.
- Pydantic2 profiles are isolated to avoid dependency conflicts. Use the base file plus at most one
  profile per environment.
- Pydantic2 manifests include constraints from [`pyproject.toml`](../../pyproject.toml)
  (`tool.di_effect.optional_requirements_constraints`) to keep dev tooling compatible (for example
  `markdown-it-py<4`, `packaging>=25,<26`).
- The dataeng profile's `soda` extra is limited to Python >=3.9,\<3.12 because `dask-sql` has no
  Python 3.12 wheel path on the hosted-smoke baseline and falls back to a Rust source build. The
  default Python 3.12 dataeng lock intentionally excludes `soda-core-pandas-dask`/`dask-sql`; set
  `PYTHON_DATAENG_LOCK` to a supported Python (3.9-3.11) when regenerating a full soda lock for a
  supported runtime.

[ref-1]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-10]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-11]: requirements-optional-pydantic2-dataeng.lock
[ref-12]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-13]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-14]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-2]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-3]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-4]: requirements-optional-pydantic2-orchestration.txt
[ref-5]: requirements-optional-pydantic2-orchestration.lock
[ref-6]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
[ref-7]: requirements-optional-pydantic2-governance.txt
[ref-8]: requirements-optional-pydantic2-governance.lock
[ref-9]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
