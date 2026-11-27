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
decision_changed: 2026-11-14
record_reviewed: 2026-11-15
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

The layout has to meet nine functional requirements:

- Optional extension packages.
- Unified versioning and documentation.
- Governance for third-party integrations.
- A compatibility matrix across the core and the extensions.
- Extension contract versioning for hooks and public APIs.
- A Python portability boundary with a dedicated Python portability package
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- A minimal application workflow that stays extension-free and testable.
- App-layer minimization patterns that are documented and must remain valid
  ([Enterprise Positioning](../guides/usage/enterprise-positioning.md) and
  [Application Patterns](../guides/usage/application-patterns.md)).
- Adapter contracts that enforce an explicit scope, error boundaries and the optional dependency
  policy.

It rests on three assumptions:

- Semantic versioning: the core and the extensions follow semantic versioning.
- Entry points: plugins register through entry points
  ([DR-0025](dr-0025-optional-dependencies.md)).
- Documentation index: a central extension index is maintained in the core documentation.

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

The record selected a package ecosystem layout with core, utility, contract, surface, adapter,
capability and system hosts. Two of those hosts lost their distribution on 2026-11-14: the contract
host and the shared surface host. The evidence below names the commits and what the remaining
packages own.

The record laid the layout out in four tiers:

| Tier       | Role                                         | Examples                                                                                                                                                                                                                                                                       |
| ---------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Core       | Core kernel                                  | [di-effect-core](../../packages/di-effect-core/README.md)                                                                                                                                                                                                                      |
| Stdlib     | Optional utilities with no runtime semantics | [di-effect-stdlib](../../packages/di-effect-stdlib/README.md)                                                                                                                                                                                                                  |
| Extensions | Optional packages                            | [di-effect-observability](../../packages/di-effect-observability/README.md), [di-effect-data](../../packages/di-effect-data/README.md), [di-effect-orchestration](../../packages/di-effect-orchestration/README.md), [di-effect-test](../../packages/di-effect-test/README.md) |
| Ecosystem  | Third-party plugins                          | Industry adapters, partner tooling                                                                                                                                                                                                                                             |

Five rules follow:

- Optional capabilities are grouped as extras in the package manifests, for example config,
  validation, performance, immutables and parallel, so the core stays focused and dependency-robust.
- Stdlib provides config, serde and logging utilities. The core does not depend on stdlib, and stdlib
  may depend on core types.
- Extension packages reuse existing dependencies, such as dynaconf, structlog, prometheus,
  opentelemetry and networkx, rather than reimplementing stacks.
- Extension packages follow semantic versioning and publish their compatibility range against the
  core version.
- Runtime backport wrappers are retired, and backend selectors live in the core
  ([DR-0032](dr-0032-python-portability-boundary.md)).

The layout was selected over a monolithic distribution for a focused core, controlled optionality
and clear governance. It costs documentation discipline. A monolithic distribution installs in one
step but carries a high dependency weight and a high audit burden.

Six rules guide the placement of a new extension:

- Keep optional capability dependencies out of the core import path; use the optional loader
  ([DR-0025](dr-0025-optional-dependencies.md)).
- Release extensions as separately versioned packages.
- Provide a single index of supported extensions.
- Use [di-effect-stdlib](../../packages/di-effect-stdlib/README.md) for shared config, serde and
  logging utilities, and keep the core free of stdlib dependencies.
- Prefer extras-based installation for optional dependencies shared by the core and stdlib, and
  separate packages for large integrations.
- Keep app-layer minimization patterns aligned with
  [Enterprise Positioning](../guides/usage/enterprise-positioning.md) and
  [Code Examples](../guides/usage/code-examples.md); do not add facades or implicit scanning.

The record held the extension index itself and declared its entries the single source of truth.
Five rules governed it:

- The extension index is the single source of truth for the supported packages and their
  compatibility.
- Each entry gave a package, a tier, its dependencies and a minimum core version, which was `1.x`
  for every entry.
- The index used four tiers: tier 2 for shared shells and core-aligned extensions, tier 3 for
  integrations, tier 4 for advanced extensions and tier 5 for enterprise scenarios.
- If an extension exposes extras, align them to the optional groups of the package manifest, which
  are their single source of truth.
- The stdlib modules for config, serde and logging live in `di-effect-stdlib` and are not listed in
  the extension index.

Two rules govern compatibility:

- Publish a compatibility matrix in the documentation to reduce integration risk.
- A breaking hook change requires a major version bump in the extensions.

Each invariant leads to one part of the layout. Core independence gives the layered ecosystem, and
discoverability gives the extension index and its governance.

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
| Fragmented docs            | Confusion        | Medium | Central extension index and version matrix  |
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
- Every dependency of one package on another has the floor `0.4.0` in its manifest, and `VERSION`
  holds `0.4.0`.

Checked on the same day, the code differs from the decision in six ways. None is repaired here.

- The contract host and the shared surface host have no distribution. `di-effect-contracts` and
  `di-effect-surface` were removed on 2026-11-14 (`6aeb5da45`), together with `di-effect-ai` and
  `di-effect-security`, two of the capability hosts. `di-effect-tooling`, one of the system hosts,
  was removed the same day (`85d392a43`). The package metadata file that assigned those roles left
  with that second commit. Nine packages remain. `packages/README.md` gives the core the
  declarations, schemas and IR records that every package shares, gives `di-effect-adapters` the
  event envelope that the adapters exchange, and names the `di_effect_cli.plugins` entry point as
  the mount for other invocation shapes.
- The dedicated Python portability package is gone. `di-effect-compat` left on 2026-05-20
  (`5ff5614f0`), the commit that added `di-effect-foundation` in its place, and
  `di-effect-foundation` left on 2026-05-22 (`07c9eb81f`). Neither exists under `packages/` today.
  [DR-0032](dr-0032-python-portability-boundary.md) owns the portability boundary and rules that
  no forwarding package is added.
- No page holds an extension index. A search of the tracked tree outside the archived OpenSpec
  changes finds the phrase in this record only. The entries the record held do not match the
  packages either. Four entries named a removed package as their own, a fifth named
  `di-effect-contracts` among its packages, and four listed a removed distribution as a
  dependency, one of them that fifth entry. Five kept packages declare other dependencies than
  their entry gave. Adapters depends on the core and stdlib; its entry gave the core and
  contracts. The CLI depends on the core and stdlib; its entry gave the core, stdlib and tooling.
  Governance depends on the core and stdlib; its entry gave the core. Observability depends on
  the core, with stdlib only inside an extra; its entry gave the core and stdlib. Orchestration
  depends on the core, stdlib, adapters and data; its entry gave the core, contracts, data and
  stdlib. The entries of `di-effect-data` and `di-effect-test` match their manifests. The minimum
  core version of `1.x` matches no manifest: each names the core with the floor `0.4.0`.
- No page was found that publishes a compatibility matrix across the core and the extensions. A
  search for the phrase outside the decision records, the planning pages and the archived OpenSpec
  changes prints two guides of the data platform. One instructs to publish such a matrix. The
  other uses the phrase as the title of a table of policies per orchestrator.
- No package is versioned separately. Every manifest takes its version from the root `VERSION`
  file. Eight manifests took that source on 2026-11-14 (`35adfbc18`); before that commit each of
  them declared `version` itself. The observability manifest took it when the package was restored
  the same day (`423f31fd7`).
- Of the five extras the first rule names, four exist: `immutables` in the core, and `config`,
  `validation` and `parallel` in stdlib. No extra is named `performance`.

The original cited DR-0025 for the entry-point assumption, and the Context keeps the citation.
DR-0025 does not mention entry points.

The ruling changed twice after its last recorded amendment, and the table below now holds both
changes:

- Until 2026-05-22 the record selected a five-tier layout with a dedicated compat tier. That tier
  left the record on 2026-05-22 with its package, and the selected approach took the wording by
  host roles that the Decision section states.
- On 2026-11-14 the contract host and the shared surface host lost their distributions, as the
  first difference above states.

A third change has no row in the table: on 2026-05-10 (`e3c67115f`) the entries of the extension
index were replaced, and 27 entries became 15.

The original appendix carried two sketches, and both were dropped. The extension index sketch
listed fifteen entries that are not true of the packages today; the Decision section keeps what
the index ruled. The compatibility matrix sketch named a `config` package and version pairs that
match no manifest; its two notes are the two compatibility rules above. The layering diagram moved
to the [appendix](dr-0020-enterprise-architecture/appendix.md) verbatim.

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
| 1.9     | 2026-11-14 | Amended   | Withdraw the contract host and the shared surface host with their distributions |
| 1.8     | 2026-05-22 | Amended   | Withdraw the compat tier with its package; restate the layout by host roles     |
| 1.7     | 2026-02-01 | Clarified | Refresh extension index dependencies (core/stdlib alignment)                    |
| 1.6     | 2026-01-29 | Amended   | Reinforce curated dependency policy and app-layer minimization                  |
| 1.5     | 2026-01-26 | Amended   | Add compat tier and adapter contract constraints                                |
| 1.4     | 2026-01-26 | Amended   | Promote to Accepted; confirm extension index SSOT                               |
| 1.0     | 2026-01-22 | Accepted  | Initial ecosystem draft                                                         |
