# Packages

This directory contains tracked monorepo packages. Put importable product code here, not at the repo
root.

---

## Placement Rules

- `packages/<package>/pyproject.toml`: package-local metadata and build inputs.
- `packages/di-effect-core/hatch_build.py`: the build hook that every manifest names; it floors each
  requirement on another package of the workspace at the version.
- `packages/<package>/src/<module>/`: importable runtime code only.
- `packages/<package>/src/<module>/pkgdata/`: static package payload shipped with the wheel.
- `packages/<package>/README.md`: package-local overview, public entrypoints, and the canonical
  release-doc links to [`docs/reference/release/README.md`](../docs/reference/release/README.md)
  and [`CHANGELOG.md`](../CHANGELOG.md).

Do not place these here:

- repo-wide docs, decisions, or runbooks: use [`docs/`](../docs) or
  [`openspec/`](../openspec).
- test suites or snapshots: use [`tests/`](../tests).
- generated output: use the root `build/` homes, `build/runtime/tool-cache/` for caches,
  `build/runtime/work/` for working state and local data, `build/evidence/` for reports and
  evidence, and `build/artifacts/` for built artifacts.
- shared non-package resource packs: use [`resources/`](../resources).
- package roots never own release history; keep it only in [`CHANGELOG.md`](../CHANGELOG.md), and
  link both it and [`docs/reference/release/README.md`](../docs/reference/release/README.md) from
  each package README. Do not add release-history-like files (`CHANGELOG.md`, `HISTORY.md`,
  `NEWS.md`, `RELEASE_HISTORY.md`, and similar), forwarding stubs, or any secondary release-history
  surface.

---

## Semantic Adjacency

- Keep each package root thin; prefer semantic subpackages before adding wide sibling module
  surfaces.
- Introduce a new package only for a durable owned subject, not for temporary migration residue.
- Keep optional integrations in extension packages rather than widening core packages.

## Package Placement

The import contract `product-layers` in
[`import-linter.toml`](../.config/checks/import-linter/import-linter.toml) orders the packages in
layers: a package imports only the layers below it.

The nine packages and what each one owns:

- `di-effect-core`: execution substrate such as `Result`, `Effect`, `Computation`, the injector,
  scopes, hooks, events, serde, and the optional-dependency catalog. Declarations and schemas that
  every package shares live beside the substrate that consumes them here.
- `di-effect-stdlib`: optional utilities (config, logging, casting, validation, parallelism) with no
  product semantics of their own.
- `di-effect-adapters`: the code that loads a backend's client or opens the connection to it, for
  databases, caches, object stores, file transfer, HTTP and messaging; the SQL, payload and
  credential helpers over those clients; and the event envelope those adapters exchange. A domain
  package keeps the semantics over a client it is given.
- `di-effect-data`: the pipeline DSL, canonical data contracts, pipeline and query IR, runtime IO,
  and dataframe/lakehouse helpers.
- `di-effect-orchestration`: orchestration compilation, provider platform projections (Airflow,
  Dagster, Prefect, DolphinScheduler), messaging, reactive, saga, and the task-invocation runtime.
- `di-effect-governance`: catalog, lineage, and audit and redaction policy views.
- `di-effect-observability`: logging, metrics, OpenTelemetry, and resource-snapshot plugins over the
  core hooks.
- `di-effect-cli`: the `di-effect` console script (doctor, init, orchestration, resources) and its
  plugin discovery; other invocation shapes mount through the `di_effect_cli.plugins` entry point.
- `di-effect-test`: fixtures, laws, and testing utilities for the packages above.

Repository automation, generation, packaging, and checks are not product code; they belong to the
repository's native tooling, not to a package.

Do not keep semantic decisions in a package only because the first implementation lived there.

---

## References

- [DR-0041: Package ontology rationale][decision-package-ontology]

[decision-package-ontology]: ../docs/decisions/dr-0041-mece-package-ontology-and-extension-modes.md
