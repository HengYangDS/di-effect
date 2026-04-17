# Requirements Manifests

Generated dependency snapshots derived from [`pyproject.toml`](../../pyproject.toml), plus tracked
CI-only constraint overlays when hosted lanes need a narrower bootstrap contract than the general
development manifest.

---

## Role

- **Role**: Generated outputs by default; tracked CI-only constraint overlays are the exception.
- **Consumers**: [Environment Setup](../../packages/di-effect-tooling/docs/runbook-registry.md#environment-setup)
  ([ENV-03](../../packages/di-effect-tooling/docs/runbook-registry.md#environment-setup),
  [ENV-04](../../packages/di-effect-tooling/docs/runbook-registry.md#environment-setup),
  [ENV-17](../../packages/di-effect-tooling/docs/runbook-registry.md#environment-setup),
  [ENV-18](../../packages/di-effect-tooling/docs/runbook-registry.md#environment-setup))

  - CI install steps.

---

## Files

- [`requirements-dev.txt`](requirements-dev.txt): dev requirements
  ([RUN-61](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-dev.lock`](requirements-dev.lock): dev lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- [`requirements-gitlab-python-compat-aarch64.txt`](requirements-gitlab-python-compat-aarch64.txt):
  tracked GitLab arm64 Python 3.7/3.8 constraint overlay for wheel-backed compat bootstrap.
- [`requirements-optional-pydantic1.txt`](requirements-optional-pydantic1.txt): optional
  pydantic\<2
  ([RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic1.lock`](requirements-optional-pydantic1.lock): optional
  pydantic\<2 lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- [`requirements-optional-pydantic2.txt`](requirements-optional-pydantic2.txt): optional
  pydantic>=2 base (AI/LLM)
  ([RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2.lock`](requirements-optional-pydantic2.lock): optional
  pydantic>=2 base lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- [`requirements-optional-pydantic2-orchestration.txt`](requirements-optional-pydantic2-orchestration.txt):
  airflow/dagster/prefect
  ([RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-orchestration.lock`](requirements-optional-pydantic2-orchestration.lock):
  orchestration lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- [`requirements-optional-pydantic2-governance.txt`](requirements-optional-pydantic2-governance.txt):
  datahub
  ([RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-governance.lock`](requirements-optional-pydantic2-governance.lock):
  governance lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- [`requirements-optional-pydantic2-db.txt`](requirements-optional-pydantic2-db.txt): dolphindb
  ([RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-db.lock`](requirements-optional-pydantic2-db.lock): db
  lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- [`requirements-optional-pydantic2-dataeng.txt`](requirements-optional-pydantic2-dataeng.txt):
  soda
  ([RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- [`requirements-optional-pydantic2-dataeng.lock`](requirements-optional-pydantic2-dataeng.lock):
  dataeng lockfile
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).

---

## Generation

- `.txt` manifests are generated from [`pyproject.toml`](../../pyproject.toml)
  ([RUN-61](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync),
  [RUN-63](../../packages/di-effect-tooling/docs/runbook-registry.md#dependency--tooling-sync)).
- `requirements-gitlab-python-compat-aarch64.txt` is a tracked CI bootstrap overlay, not a generated
  manifest, because it constrains only the hosted GitLab arm64 legacy compat lanes.
- `.lock` files are pinned with the repo lock tooling
  ([RUN-72](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts),
  [RUN-73](../../packages/di-effect-tooling/docs/runbook-registry-justfile-and-ci.md#justfile-shortcuts)).
- Lock compilation uses `uv pip compile --universal --no-strip-markers` to keep a single lock
  portable across Windows/Linux/macOS while preserving platform markers.

---

## Notes

- Optional splits are mutually exclusive; choose one per environment.
- Pydantic2 profiles are isolated to avoid dependency conflicts. Use the base file plus at most one
  profile per environment.
- Pydantic2 manifests include constraints from [`pyproject.toml`](../../pyproject.toml)
  (`tool.di_effect.optional_requirements_constraints`) to keep dev tooling compatible (for example
  `markdown-it-py<4`, `packaging>=26`).
- The dataeng profile (soda) is limited to Python >=3.9,\<3.12 because `dask-sql` wheels are
  unavailable for Python 3.12 on Windows. The py312 dataeng lock includes only shared constraints;
  recompile with a supported Python (3.9-3.11) to pin soda dependencies for supported versions.
