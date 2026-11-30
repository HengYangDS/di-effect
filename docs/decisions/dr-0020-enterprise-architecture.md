---
subject: di-effect:decision:dr-0020
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/README.md
    - ../../pyproject.toml
decision_id: DR-0020
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0020: Enterprise Architecture and Ecosystem Layout

## Context

Enterprise users need a dependency-robust core with optional extensions. A monolithic distribution
raises dependency risk, while a fragmented ecosystem can fracture documentation and support.

The question is how the ecosystem is layered, so that the core stays independent and
dependency-robust while extensions stay discoverable and governed. Three invariants bound the
answer:

- Core independence: the core runs on its own, with curated stable dependencies.
- Discoverability: extensions are documented and versioned consistently.
- App-layer minimization: the minimal application workflow and its patterns stay extension-free and
  deterministic.

The layout has to meet seven functional requirements:

- Optional extension packages.
- Unified versioning and documentation.
- Governance for third-party integrations.
- Extension contract versioning for hooks and public APIs.
- A minimal application workflow that stays extension-free and testable.
- App-layer minimization patterns that are documented and must remain valid
  ([Enterprise Positioning](../guides/usage/enterprise-positioning.md) and
  [Application Patterns](../guides/usage/application-patterns.md)).
- Adapter contracts that enforce an explicit scope, error boundaries and the optional dependency
  policy.

It rests on two assumptions:

- Semantic versioning: the core and the extensions follow semantic versioning.
- Entry points: a plugin of the CLI registers in the entry-point group `di_effect_cli.plugins`,
  which
  [`doctor/runtime/constants.py`](../../packages/di-effect-cli/src/di_effect_cli/doctor/runtime/constants.py)
  declares.

Three non-goals follow: no single package that bundles all enterprise features, no certification of
external plugins by default, and no deployment pipelines or artifact repositories.

Other owners set the constraints, and this record refers to them without restating them:

- Core independence: the core package carries no mandatory extension.
- Hook-based extensibility: extensions integrate through hooks
  ([DR-0011](dr-0011-observability-strategy.md), [DR-0027](dr-0027-hook-contracts.md),
  [DR-0015](dr-0015-opentelemetry.md)).
- Dependency versions: the package manifest owns the dependency ranges.
- Python runtime boundary: standard-library APIs are imported directly, and backend selection lives
  in `di_effect_core.runtime.maps.backend`
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- Stdlib boundary: the core does not depend on
  [`di-effect-stdlib`](../../packages/di-effect-stdlib/README.md); stdlib may depend on core types.
- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Dependency reuse: prefer mature packages from the package manifest and avoid bespoke frameworks.
- Dependency policy: curated dependencies are allowed; zero dependencies is not a design goal.
- Typing portability: typing names come from the standard library. Runtime backport wrappers are
  retired ([DR-0008](dr-0008-backports-integration.md)) and a typing backport may return only after
  a new ruling on Python portability.
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Compatibility and dependency policy are referenced here, not duplicated.

## Decision

The ecosystem is nine packages in four tiers, released on one train.
[`packages/README.md`](../../packages/README.md) lists the packages and what each owns, and the
import contract `product-layers` in
[`import-linter.toml`](../../.config/checks/import-linter/import-linter.toml) holds the direction
between them:

| Tier       | Role                                         | Examples                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ---------- | -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Core       | Core kernel                                  | [di-effect-core](../../packages/di-effect-core/README.md)                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Stdlib     | Optional utilities with no runtime semantics | [di-effect-stdlib](../../packages/di-effect-stdlib/README.md)                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Extensions | Optional packages                            | [di-effect-adapters](../../packages/di-effect-adapters/README.md), [di-effect-data](../../packages/di-effect-data/README.md), [di-effect-orchestration](../../packages/di-effect-orchestration/README.md), [di-effect-governance](../../packages/di-effect-governance/README.md), [di-effect-observability](../../packages/di-effect-observability/README.md), [di-effect-cli](../../packages/di-effect-cli/README.md), [di-effect-test](../../packages/di-effect-test/README.md) |
| Ecosystem  | Third-party plugins                          | Industry adapters, partner tooling                                                                                                                                                                                                                                                                                                                                                                                                                                                |

Five rules follow:

- Optional capabilities are grouped as extras in the package manifests, for example config,
  validation, immutables and parallel, so the core stays focused and dependency-robust.
- Stdlib provides config, logging, casting, validation and parallelism utilities; serialization is
  the core's ([DR-0026](dr-0026-serialization-strategy.md)). The core does not depend on stdlib, and
  stdlib may depend on core types.
- Extension packages reuse existing dependencies, such as dynaconf, structlog, prometheus,
  opentelemetry and networkx, rather than reimplementing stacks.
- The packages follow semantic versioning on one release train: every manifest takes its version
  from the root `VERSION` file, and the build floors each requirement on another package of the
  workspace at that version.
- Runtime backport wrappers are retired, and backend selectors live in the core
  ([DR-0032](dr-0032-python-portability-boundary.md)).

The layout was selected over a monolithic distribution for a focused core, controlled optionality
and clear governance. It costs documentation discipline. A monolithic distribution installs in one
step but carries a high dependency weight and a high audit burden.

Five rules guide the placement of a new extension:

- Keep optional capability dependencies out of the core import path; use the optional loader
  ([DR-0025](dr-0025-optional-dependencies.md)).
- Release every package on the one train, with the version of the root `VERSION` file.
- Use [di-effect-stdlib](../../packages/di-effect-stdlib/README.md) for shared config and logging
  utilities, and keep the core free of stdlib dependencies.
- Prefer extras-based installation for optional dependencies shared by the core and stdlib, and
  separate packages for large integrations.
- Keep app-layer minimization patterns aligned with
  [Enterprise Positioning](../guides/usage/enterprise-positioning.md) and
  [Code Examples](../guides/usage/code-examples.md); do not add facades or implicit scanning.

The package list in [`packages/README.md`](../../packages/README.md) and the package manifests own
which packages exist, what each depends on and which extras it offers. The optional groups of a
manifest are the single source of truth for its extras.

One rule governs compatibility: a breaking hook change requires a new major version of the release
train. With one version for every package, no compatibility matrix is published.

Each invariant leads to one part of the layout. Core independence gives the layered ecosystem, and
discoverability gives the one package list and the manifests.

The core stays dependency-robust and does not depend on stdlib or the extensions. Stdlib and the
extensions may depend on the core and integrate through hooks and explicit extras. The
[appendix](dr-0020-enterprise-architecture/appendix.md) holds the layering diagram.

## Alternatives Rejected

The record weighed two other layouts and adopted neither:

| Option                 | Assessment           | Conclusion  |
| ---------------------- | -------------------- | ----------- |
| All-in-one package     | Heavy dependencies   | Not adopted |
| Fully community-driven | Uncontrolled quality | Not adopted |

The assessment column is the whole reason the record gives for each. The record compares no other
layout.

## Consequences and Boundary

The layout has two advantages:

- Supply chain control: the core stays dependency-robust with curated stable dependencies.
- Ecosystem growth: extensions can evolve independently.

It carries two risks:

| Risk                       | Impact           | Level  | Mitigation                                  |
| -------------------------- | ---------------- | ------ | ------------------------------------------- |
| Fragmented docs            | Confusion        | Medium | One package list and one release train      |
| Extension quality variance | Maintenance risk | Medium | Reference implementations and certification |

The boundary of the record:

- It defines the ecosystem layering and the package boundaries, and it leaves core semantics
  unaffected. It applies to [di-effect-core](../../packages/di-effect-core/README.md).
- No package bundles all enterprise features.
- External plugins are not certified by default.
- Deployment pipelines and artifact repositories are out of scope.
- Keep the core dependency-robust and focused, and place enterprise features in layered packages that
  follow this layout.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Evidence and Revisit

The kept owners of these facts are:

- The nine packages and what each one owns: [`packages/README.md`](../../packages/README.md).
- The workspace and the per-package ranges: the root [`pyproject.toml`](../../pyproject.toml) and
  each package manifest, for example
  [`packages/di-effect-core/pyproject.toml`](../../packages/di-effect-core/pyproject.toml).
- The import boundaries between the packages:
  [`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml).
- The hook surface: [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py).
- The optional-dependency loader:
  [`optional/core.py`](../../packages/di-effect-core/src/di_effect_core/optional/core.py).
- The engineering conventions: [CONTRIBUTING.md](../../CONTRIBUTING.md).

Checked on 2026-11-15, these parts of the decision hold in the code:

- The core manifest declares six runtime dependencies (`attrs`, `packaging`, `pyrsistent`,
  `pluggy`, `lazy-object-proxy`, `cachetools`) and no sibling package. A search under
  `packages/di-effect-core/src` for an import of any other `di-effect` package prints no file; the
  same search for `di_effect_core` prints 133 files there. Stdlib imports the core in 33 files.
- Three observability plugins import `di_effect_core.hooks`: `plugins/logging.py`,
  `plugins/metrics.py` and `plugins/opentelemetry.py`.
- The reused dependencies are declared where the rule expects them: `dynaconf` and `structlog` in
  stdlib, `structlog`, `prometheus-client` and `opentelemetry-api` in observability, and `networkx`
  under the core extra `graph`.
- A plugin entry point exists: `PLUGIN_GROUP` in
  [`doctor/runtime/constants.py`](../../packages/di-effect-cli/src/di_effect_cli/doctor/runtime/constants.py)
  holds `di_effect_cli.plugins`, and the manifest of `di-effect-orchestration` declares one entry
  in that group.
- Read on 2026-12-01: no manifest writes a floor on another package of the workspace. The
  metadata hook [`hatch_build.py`](../../packages/di-effect-core/hatch_build.py), which every
  manifest names, floors each such requirement at the version when the package is built, and
  [`test_package_versions.py`](../../tests/unit/di_effect_core/test_package_versions.py) checks
  the floors in the metadata of the built packages. `VERSION` holds `0.4.0`.

The ruling changed twice after its last recorded amendment, and the table below now holds both
changes:

- Until 2026-05-22 the record selected a five-tier layout with a dedicated compat tier. That tier
  left the record on 2026-05-22 with its package, and the selected approach took a wording by host
  roles.
- On 2026-11-14 the contract host and the shared surface host lost their distributions
  (`6aeb5da45`), with `di-effect-ai` and `di-effect-security`; `di-effect-tooling` left the same
  day (`85d392a43`).

A third change has no row in the table: on 2026-05-10 (`e3c67115f`) the entries of the extension
index were replaced, and 27 entries became 15.

The original appendix carried two sketches, and both were dropped. The extension index sketch
listed fifteen entries that are not true of the packages today; the package list and the
manifests own what the index ruled. The compatibility matrix sketch named a `config` package and
version pairs that match no manifest; its two notes became the compatibility rule above. The
layering diagram moved to the [appendix](dr-0020-enterprise-architecture/appendix.md) verbatim.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the five-layer effect architecture,
[DR-0008](dr-0008-backports-integration.md) for the retired backports,
[DR-0011](dr-0011-observability-strategy.md) for observability,
[DR-0015](dr-0015-opentelemetry.md) for OpenTelemetry,
[DR-0025](dr-0025-optional-dependencies.md) for optional dependencies,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts and
[DR-0032](dr-0032-python-portability-boundary.md) for the Python portability boundary.

Revisit if a new capability cannot fit the declared package roles without the core depending on an
extension or a second semantic owner.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record changed
as follows:

| Version | Date       | Class     | Change                                                                          |
| ------- | ---------- | --------- | ------------------------------------------------------------------------------- |
| 2.0     | 2026-12-01 | Amended   | Nine packages on one train; the index, the matrix and separate versions leave   |
| 1.9     | 2026-11-14 | Amended   | Withdraw the contract host and the shared surface host with their distributions |
| 1.8     | 2026-05-22 | Amended   | Withdraw the compat tier with its package; restate the layout by host roles     |
| 1.7     | 2026-02-01 | Clarified | Refresh extension index dependencies (core/stdlib alignment)                    |
| 1.6     | 2026-01-29 | Amended   | Reinforce curated dependency policy and app-layer minimization                  |
| 1.5     | 2026-01-26 | Amended   | Add compat tier and adapter contract constraints                                |
| 1.4     | 2026-01-26 | Amended   | Promote to Accepted; confirm extension index SSOT                               |
| 1.0     | 2026-01-22 | Accepted  | Initial ecosystem draft                                                         |
