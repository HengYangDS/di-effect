# Package Metadata Policy

- **Goal**: Keep package metadata SSOT, MECE, and DRY across the monorepo.
- **Scope**: `packages/*/pyproject.toml` (PEP 621). Root [`pyproject.toml`](../../../pyproject.toml)
  is tooling SSOT.
- **Owner**: Architecture Committee
- **Status**: Active
- **Last Updated**: 2026-04-26
- **Reference map**: [Reference Guides Index](README.md)

---

## Canonical Successors

- Each package declares its direct dependencies only; transitive deps are not a contract.
- Version, `requires-python`, license, authors, and readme are consistent across packages.
- Root [`pyproject.toml`](../../../pyproject.toml) remains tooling SSOT. Use
  `di-effect docs release bump <version-or-part>` to align one release train end to end: package
  `project.version` fields, internal `di-effect-*>=X.Y.Z` dependency floors, and affected
  `packages/*/requirements.txt` outputs. By default it also mirrors the chosen version into the
  repo-root tooling surface; package release authority still lives in `packages/*/pyproject.toml`
  with `di-effect-core` as the canonical metadata source.
- Package roots do not own release history; do not add `packages/*/CHANGELOG.md` or forwarding
  stubs. Every `packages/*/README.md` must link to
  [`docs/operations/release/README.md`](../../operations/release/README.md) and
  [`docs/operations/release/CHANGELOG.md`](../../operations/release/CHANGELOG.md). The changelog is
  the single release-history surface; the release hub is the canonical navigation entrypoint.
- Package names are the distribution names; module names live under `src/`.

---

## Notes

- Machine SSOT lives in
  [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml).
- Every package must declare one topology row with `track`, `role`, `disposition`, `reason`, and
  `target` when folded.
- [`assembly_dependency_contracts.toml`][ref-1] is a derived enforcement surface. It must admit the
  internal dependencies that topology requires and must not silently contradict package topology
  truth.
- `track` expresses whether the package belongs to the shared substrate/boundary layer, the
  repository self-hosting system, or the `di-effect` capability system: `shared`, `system`, or
  `capability`.
- `role` expresses the package function inside that track: `kernel`, `foundation`, `contracts`,
  `subject`, `surface`, `adapter`, `operations`, or `proof`.
- `disposition = "keep"` means the package is an active top-level host on the current physical
  surface. A kept package may still be a staging shell instead of a target-state canonical root.
- `disposition = "fold"` means the package is migration residue and must converge into its canonical
  host.
- `disposition = "dissolve"` means the package is residue that must disappear through redistribution
  rather than by folding into one host.
- A package may still exist physically while marked `fold`; during that period it is not
  architecture truth, only migration residue.
- A package with `disposition = "keep"` must not add direct internal dependencies on packages marked
  `fold` or `dissolve`; route through the canonical keep host instead.
- Derived enforcement surfaces such as [`assembly_dependency_contracts.toml`][ref-2] and
  [`import_boundary_contracts.toml`][ref-3] must reference only topology-declared packages and must
  not reopen retired entities.
- Use [ADR-040][ref-4] as the current-state package-boundary rationale and this policy file as the
  machine-executable contract.
- Use [ADR-041](../../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md) for the
  target-state system/capability package ontology after destructive host narrowing and package
  retirement waves.

---

## pyproject Layout and Ordering (Required)

### Section Order

Use the same structure in every `packages/*/pyproject.toml`:

1. Build System Configuration (`[build-system]`)
1. Project Metadata (`[project]`)
1. Runtime Dependencies (`dependencies` inside `[project]`)
1. Entry Points (`[project.scripts]` / `[project.entry-points.*]`, when present)
1. Optional Dependencies (`[project.optional-dependencies]`, when present)
1. Build Tool Configuration (`[tool.hatch.build.targets.wheel]`)

Use the standard divider style (same as `quant-utils-base`):

```text
# ==============================================================================
# Section Title
# ==============================================================================
```

and intra-section dividers:

```text
# ---------------------------------------------------------------------------
# Subsection Title
# ---------------------------------------------------------------------------
```

### Field Order Inside `[project]`

Keep the metadata keys in this order: `name`, `version`, `description`, `readme`, `requires-python`,
`license`, `authors`, `dependencies`.

### Dependency Grouping + Order

- **Internal deps first**: list all `di-effect-*` dependencies before third-party deps.
- **Internal order**: follow the ecosystem tiers from
  [`eco-001-ecosystem-plan.md`](../../planning/archive/eco-001-ecosystem-plan.md) (core → compat →
  stdlib → tiered packages in tier order).
- **Third-party groups**: use functional groups and omit empty ones: Foundation (type system +
  metadata), Immutable Data, Plugin/Runtime, Caching/Resilience, CLI Runtime, Test Runtime, Other.
- **Compatibility packages** (`di-effect-foundation`): group by python portability capability
  (foundation, immutables, async/context, decorators/dispatch, importlib metadata/resources,
  graph/timezone, toml), not by Python version ordering.
- **Within a group**: sort by package name; for version-split entries, list the baseline (smaller
  Python) constraint first and the modern constraint second; keep variants adjacent.
- **Version ranges**: always write bounds in ascending order (`>=min,<max`); never reverse. Apply
  the same rule to `requires-python` and dependency specifiers.

### Optional Dependencies + `all`

- Use a single **Capability Extras** block for named extras.
- Preserve declared extra order (do not auto-sort).
- `all` is required whenever extras exist and must list only `project[extra]` entries, in the same
  order as the declared capability extras.

### Layout Automation (Required)

- Regenerate canonical layouts: `di-effect repo package layout pyproject`
- Check layouts without rewriting: `di-effect repo check layout package-pyproject`
- Narrow to a package:
  `di-effect repo check layout package-pyproject --package di-effect-foundation`
- Policy gate (layout): `di-effect repo check layout package-pyproject`

---

## Required Fields (PEP 621)

| Field                     | Policy                   | Notes                                             |
| ------------------------- | ------------------------ | ------------------------------------------------- |
| `[build-system]`          | `hatchling`              | Single build backend across packages.             |
| `project.name`            | `di-effect-*`            | Distribution name, kebab-case.                    |
| `project.version`         | Monorepo release version | Keep versions aligned for a single release train. |
| `project.requires-python` | `>=3.12,<3.15`           | SSOT for supported Python range.                  |
| `project.license`         | Apache-2.0               | Use the root [LICENSE](../../../LICENSE).         |
| `project.readme`          | `README.md` (Markdown)   | Use the file + content-type form.                 |
| `project.authors`         | `di-effect contributors` | Shared authorship line.                           |

---

## Optional Metadata (Uniform Only)

- `project.urls`, `project.keywords`, and `project.classifiers` are intentionally omitted unless
  defined across all packages.
- If added, they must be identical for every package and synced via
  `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency`
  `sync_metadata.py` ([source][ref-5]).
- Keep package-specific positioning in the package README instead of per-package keywords.

---

## Build Targets (Hatch)

- Each package defines `[tool.hatch.build.targets.wheel]`.
- `include = ["/src/<module>"]` where `<module>` is `project.name` with `-` -> `_`.
- `sources = ["src"]`.
- Package distributions force-include repo-root legal files instead of duplicating them per package.
- `[tool.hatch.build.targets.wheel.force-include]` and
  `[tool.hatch.build.targets.sdist.force-include]` map `../../LICENSE` -> `LICENSE` and
  `../../NOTICE` -> `NOTICE`.
- Keep this in sync with [RUN-67](runbook-registry.md).

---

## Dependency Policy

- `di-effect-core` is the base runtime dependency for extension packages.
- `di-effect-foundation` provides backports and compatibility shims; use it when a package imports
  compat helpers.
- Internal `di-effect-*` dependencies must declare the current release-train lower bound
  (`>=<monorepo release version>`) in both `dependencies` and `optional-dependencies`.
- Do not add pre-3.12 marker splits to active package metadata.
- Third-party dependencies (including optional extras) must declare a minimum version.
- Dependency marker sets must be consistent across packages; do not mix marker variants for the same
  dependency.
- Within a package, a dependency must use the same marker set across dependency groups (dependencies
  vs extras).
- Align optional dependency markers with upstream `requires_python` to avoid unsupported installs.
- Keep third-party minimums aligned with [`pyproject.toml`](../../../pyproject.toml) SSOT
  (ADR-008/032).

### New Dependency Evaluation (Python 3.12+)

Before adding a new third-party dependency, all criteria below must hold:

- **Python support**: Must support Python 3.12+ within the active repository epoch. If not, defer
  the dependency behind a separate design-prep or post-epoch task rather than reintroducing pre-3.12
  compatibility surfaces.
- **Net reduction**: Demonstrably reduces duplicated logic or complexity (rule of three); prefer
  removing existing helpers to offset added surface area.
- **No hot-path regressions**: Do not add runtime overhead to core hot paths; optional extras are
  required for heavy or optional features.
- **Boundary fit**: Compatibility/backport behavior must live behind the Python-portability boundary
  and follow fail-fast rules for required deps.
- **MECE/SSOT alignment**: Dependencies must fit the existing grouping and marker rules; do not
  introduce overlapping capabilities or duplicate sources of truth.

If a dependency fails any criterion, do not add it; refactor or consolidate existing code instead.

---

## Optional Extras Policy

- Extras are MECE and map to one capability per key (`redis`, `kafka`, `otel`, `pandas`).
- `all` is the union of all extras in the package and must be complete.
- Keep extra names consistent across packages (for example, `redis`, `kafka`, `pandas`).

---

## Shared Extras Registry (Multi-Package)

This registry lists extras that appear in more than one package. Single-package extras are owned by
the package that defines them and are not listed here.

Auto-generated table. Run [RUN-65](runbook-registry.md) to refresh.

<!-- extras-shared:start -->

| Extra   | Packages                                                    | Notes                           |
| ------- | ----------------------------------------------------------- | ------------------------------- |
| kafka   | di-effect-adapters, di-effect-data, di-effect-orchestration | Streaming clients and adapters. |
| logging | di-effect-observability, di-effect-stdlib                   | Structured logging helpers.     |
| mcp     | di-effect-ai, di-effect-surface                             | MCP adapters.                   |
| orjson  | di-effect-core, di-effect-stdlib                            | Fast JSON serialization.        |

<!-- extras-shared:end -->

When a new extra becomes multi-package, add its note in
`packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency`
`sync_policy.py` ([source][ref-6]) and rerun [RUN-65](runbook-registry.md).

---

## Per-Package Extras Summary (Excluding `all`)

Every package that defines extras must include `all` as the union. The table below omits `all` and
lists only capability extras.

Auto-generated table. Run [RUN-65](runbook-registry.md) to refresh.

<!-- extras-per-package:start -->

| Package                 | Shared extras   | Unique extras                                                                                                           |
| ----------------------- | --------------- | ----------------------------------------------------------------------------------------------------------------------- |
| di-effect-adapters      | kafka           | adbc, boto3, dolphindb, duckdb, mssql, mysql, oss, postgres, redis, sqlalchemy                                          |
| di-effect-ai            | mcp             | langchain, llama-index, openai                                                                                          |
| di-effect-cli           | none            | rich, tqdm                                                                                                              |
| di-effect-contracts     | none            | none                                                                                                                    |
| di-effect-core          | orjson          | docs, graph, makefun, resilience, wrapt                                                                                 |
| di-effect-data          | kafka           | api, croniter, dask, dbt, delta, fsspec, great_expectations, memmap, pandas, polars, pyarrow, ray, sftp, soda           |
| di-effect-foundation    | none            | immutables                                                                                                              |
| di-effect-governance    | none            | datahub, openlineage, openmetadata                                                                                      |
| di-effect-observability | logging         | metrics, otel, resources, stdlib                                                                                        |
| di-effect-orchestration | kafka           | airflow, dagster, dolphinscheduler, prefect, rabbitmq, rx, temporal                                                     |
| di-effect-security      | none            | bcrypt, cryptography, pyjwt                                                                                             |
| di-effect-stdlib        | logging, orjson | bidict, config, datetime, filelock, humanize, inflection, marshmallow, msgpack, msgspec, parallel, pydantic, validation |
| di-effect-surface       | mcp             | grpc                                                                                                                    |
| di-effect-test          | none            | none                                                                                                                    |
| di-effect-tooling       | none            | none                                                                                                                    |

<!-- extras-per-package:end -->

---

## Audit Snapshot (2026-02-09)

Uniform metadata across all packages:

- Version `0.3.0`, `requires-python >=3.12,<3.15`, Apache 2.0 license, Markdown readme (`file` +
  `content-type`).
- Authors set to `di-effect contributors`.
- Build backend: `hatchling`.
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.
- Optional dependency markers align with Python 3.12 epoch (boto3==1.23.10, marshmallow==3.14.1) and
  patch-level Python minima (python_full_version >= 3.7.1 for openai; python_full_version >= 3.6.1
  for pandas/pydantic).

Checks passing:

- [RUN-02](runbook-registry.md) (dependency consistency)
- [RUN-03](runbook-registry.md) (package metadata consistency)
- [RUN-04](runbook-registry.md) (optional dependency usage)
- [RUN-05](runbook-registry.md) (optional extras MECE/SSOT)
- [RUN-08](runbook-registry.md) (package build target consistency)

---

## Automation

- [RUN-02](runbook-registry.md): dependency consistency gate.
- [RUN-02C](runbook-registry.md): pyproject layout gate.
- [RUN-03](runbook-registry.md): package metadata consistency gate.
- [RUN-04](runbook-registry.md): optional dependency usage gate.
- [RUN-05](runbook-registry.md): optional extras MECE gate.
- [RUN-61](runbook-registry.md), [RUN-62](runbook-registry.md), [RUN-63](runbook-registry.md):
  regenerate requirements and extras lists.
- [RUN-65](runbook-registry.md): sync package metadata extras tables.
- [RUN-66](runbook-registry.md): sync package metadata fields
  (version/requires-python/license/readme/authors/build-system).
- [RUN-67](runbook-registry.md): sync package build targets (Hatch wheel include/sources).
- [RUN-69](runbook-registry.md): generate canonical pyproject layouts.

[ref-1]: ../../../.config/tooling/repo/assembly_dependency_contracts.toml
[ref-2]: ../../../.config/tooling/repo/assembly_dependency_contracts.toml
[ref-3]: ../../../.config/tooling/repo/import_boundary_contracts.toml
[ref-4]: ../../adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md
[ref-5]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency/sync_metadata.py
[ref-6]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency/sync_policy.py
