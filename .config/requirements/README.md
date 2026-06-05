# Requirements Manifests

Generated dependency snapshots derived from [`pyproject.toml`](../../pyproject.toml), plus tracked
CI-only constraint overlays when hosted lanes need a narrower bootstrap contract than the general
development manifest.

---

## Role

- **Role**: Generated outputs (do not edit by hand).
- **Authority**: Dependency truth stays in `pyproject.toml` package metadata and `tool.di_effect.*`
  requirement tables. Files here are install-time projections only.
- **Consumers**:
  [Environment Setup](../../docs/guides/reference/runbook-registry.md#environment-setup)
  ([ENV-03](../../docs/guides/reference/runbook-registry.md),
  [ENV-04](../../docs/guides/reference/runbook-registry.md),
  [ENV-17](../../docs/guides/reference/runbook-registry.md),
  [ENV-18](../../docs/guides/reference/runbook-registry.md))

  - CI install steps.

---

## Projection Families

The files in this directory are not multiple dependency authorities or multiple supported Python
epochs. They are separate projections for different install surfaces:

- `requirements-dev.*`: one Python 3.12+ developer/tooling environment projection.
- `requirements-optional-pydantic.*`: an optional validation/runtime boundary projection used for
  Pydantic compatibility proof.
- `requirements-optional-pydantic-<profile>.*`: conflict-isolated optional environment projections
  for broad ecosystem slices. A profile is a resolver lane, not proof that every included framework
  has been admitted into the semantic architecture.
- `*.lock`: pinned resolver outputs for reproducible installs. Locks are evidence artifacts over a
  generated manifest, not a new source of dependency truth.

The deeper design issue is projection granularity. A broad optional profile such as `dataeng` can
mix unrelated roles, for example compute, quality, storage, and orchestration adapters. New
framework selection work should therefore land role membranes and narrower environment profiles
before adding more packages to existing broad groups.

Profile roles are declared in [`pyproject.toml`](../../pyproject.toml)
(`tool.di_effect.optional_requirements_groups.profile_roles`) and projected into generated
requirements headers. The role string is a resolver-boundary label, not evidence that a framework is
canonical for production semantics.

| Profile         | Role Boundary                                                                                                        |
| --------------- | -------------------------------------------------------------------------------------------------------------------- |
| `orchestration` | Orchestration adapter ecosystem compatibility; not a workflow-engine admission authority.                            |
| `governance`    | Metadata and lineage adapter compatibility; not a governance-stack admission authority.                              |
| `db`            | Database, object-store, and cache connector compatibility; not a storage architecture authority.                     |
| `dataeng`       | Data engineering and data-quality ecosystem compatibility; not a lakehouse, quality, or compute-framework authority. |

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
- [`requirements-optional-pydantic-dataeng.txt`](requirements-optional-pydantic-dataeng.txt): data
  engineering and data-quality resolver lane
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
- Lock compilation uses `uv pip compile --python 3.12 --universal --no-strip-markers` to keep a
  single Python 3.12+ lock portable across Windows/Linux/macOS while preserving platform markers.

---

## Notes

- Optional profiles are mutually exclusive; choose one per environment.
- Pydantic profiles are isolated to avoid dependency conflicts. Use the base file plus at most one
  profile per environment.
- Use a profile to prove resolver compatibility and smoke coverage only. Promote a framework from a
  profile into architecture only after a concrete adapter contract, ownership boundary, policy gate,
  and production proof exist.
- Pydantic manifests include constraints from [`pyproject.toml`](../../pyproject.toml)
  (`tool.di_effect.optional_requirements_constraints`) to keep dev tooling compatible (for example
  `packaging>=25,<26`).
- The dataeng profile is generated for the active Python 3.12 epoch. Data-quality packages such as
  `soda` and `great_expectations` are compatibility-lane dependencies until an owned adapter
  contract admits a specific framework.

[guide-requirements-optional-pydantic-dataeng]: requirements-optional-pydantic-dataeng.lock
[guide-requirements-optional-pydantic-governance]: requirements-optional-pydantic-governance.txt
[guide-requirements-optional-pydantic-governance-3]: requirements-optional-pydantic-governance.lock
[guide-requirements-optional-pydantic-orchestration]: requirements-optional-pydantic-orchestration.txt
[guide-requirements-optional-pydantic-orchestration-3]: requirements-optional-pydantic-orchestration.lock
[runbook-runbook-registry-justfile-and-ci]: ../../docs/guides/reference/runbook-registry-justfile-and-ci.md#justfile-shortcuts
