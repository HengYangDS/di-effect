# Repo Ontology and RepoOS Control Plane Blueprint

- **Status**: Active
- **Last Updated**: 2026-03-26

## Purpose

This blueprint is the repository-specific landing plan for ADR-038 and the OpenSpec change `refactor-repo-ontology-and-control-plane`. It defines the concrete RepoOS target model, the control-plane file layout, and the migration sequence that makes destructive package restructuring safe.

______________________________________________________________________

## Final Axioms

1. One invariant, one owner, many derived projections.
1. Paths are storage coordinates, not canonical identity.
1. `layer` is reserved for the accepted `di-effect-core` semantic layers.
1. Domain control planes remain local to their domains.
1. Generated views, reports, and renderings never own truth.

Compressed form:

```text
Repo = Truth + Rule + Realization + Proof + State
```

______________________________________________________________________

## Canonical Planes

| Plane         | What it means                                      | Typical roots                                                                                                                                                                                                                                                                   |
| ------------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Truth`       | What the repository claims is true                 | [`openspec/specs/`](../../../openspec/specs/README.md), [`docs/adr/accepted/`](../../adr/accepted/), [`docs/dec/accepted/`](../../dec/accepted/)                                                                                                                                |
| `Rule`        | What constrains or compiles the truth              | [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/README.md), [`rules/`](../../../rules/README.md), [`docs/_meta/`](../../_meta/) for docs only                                                                                                                 |
| `Realization` | What materially implements or expresses the system | [`packages/`](../../../packages/), [`docs/`](../../README.md), [`skills/`](../../../skills/README.md), [`examples/`](../../../examples/README.md), [`scripts/`](../../../scripts/README.md), [`tools/`](../../../tools/README.md), [`resources/`](../../../resources/README.md) |
| `Proof`       | What demonstrates the realizations are valid       | [`tests/`](../../../tests/), proof scripts, drills, checks, validation reports                                                                                                                                                                                                  |
| `State`       | What the system emits at runtime                   | `var/`                                                                                                                                                                                                                                                                          |

`DocOS != RepoOS`:

- [`docs/_meta/`](../../_meta/) remains the docs-domain control plane.
- [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/README.md) becomes the repo-wide ontology and projection control plane.
- OpenSpec remains change and live behavior truth.
- Runtime readiness and execution evidence remain in the runtime and proof planes.

______________________________________________________________________

## Canonical Asset Taxonomy

Recommended stable asset kinds:

| Asset kind         | ID prefix | Default plane | Meaning                                                  |
| ------------------ | --------- | ------------- | -------------------------------------------------------- |
| `Capability`       | `cap:`    | `Truth`       | stable behavioral or governance owner                    |
| `Decision`         | `dec:`    | `Truth`       | ADR/DEC-level decision authority                         |
| `Policy`           | `pol:`    | `Rule`        | repo or domain constraint input                          |
| `Assembly`         | `pkg:`    | `Realization` | installable package or larger realization unit           |
| `Module`           | `mod:`    | `Realization` | code module or bounded implementation slice              |
| `ProofSet`         | `prf:`    | `Proof`       | tests, checks, drills, or retained proof bundles         |
| `Narrative`        | `nar:`    | `Realization` | human-facing explanation or example surface              |
| `Action`           | `act:`    | `Realization` | executable script or operation contract                  |
| `EnvironmentShell` | `sh:`     | `Realization` | tool stack, compose shell, or runtime shell              |
| `ResourcePack`     | `res:`    | `Realization` | logical resource bundle or non-code substrate            |
| `StableEntrypoint` | `entry:`  | `Rule`        | path-stability contract for humans or agents             |
| `GeneratedView`    | `view:`   | derived       | rebuildable catalog, diagram, manifest, or report        |
| `StateStream`      | `st:`     | `State`       | runtime state, evidence stream, cache, or report lineage |

The ID is canonical. The path is an attribute.

______________________________________________________________________

## Relation Model

The ontology is a typed hypergraph in practice, but the first landing only needs a small relation vocabulary:

| Relation      | Meaning                                              |
| ------------- | ---------------------------------------------------- |
| `defines`     | truth or rule object defines another asset           |
| `constrains`  | policy limits or shapes a realization or proof       |
| `realizes`    | realization materializes a capability or decision    |
| `proves`      | proof demonstrates a realization or rule             |
| `projects_to` | canonical input emits a derived view                 |
| `runs_in`     | action or proof executes inside an environment shell |
| `stabilizes`  | stable entrypoint protects a consumer-facing path    |
| `emits`       | realization or proof produces state                  |
| `supersedes`  | newer truth replaces earlier truth                   |

______________________________________________________________________

## Top-Level Mapping

Top-level directories should no longer be interpreted as one tier ladder.

| Path                                                                         | Canonical role                                                    |
| ---------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| [`openspec/`](../../../openspec/)                                            | `Truth` surface for live capability specs and change intent       |
| [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/README.md) | repo-wide `Rule` surface                                          |
| [`docs/_meta/`](../../_meta/)                                                | docs-domain `Rule` surface                                        |
| [`rules/`](../../../rules/README.md)                                         | operational `Rule` and stable entrypoint surface                  |
| [`packages/`](../../../packages/)                                            | `Realization` assemblies and modules                              |
| [`docs/`](../../README.md)                                                   | `Realization` narratives and decision truth subroots              |
| [`skills/`](../../../skills/README.md)                                       | `Realization` capability projections with agent-facing interfaces |
| [`examples/`](../../../examples/README.md)                                   | `Realization` narratives and runnable reference surfaces          |
| [`scripts/`](../../../scripts/README.md)                                     | `Realization` actions                                             |
| [`tools/`](../../../tools/README.md)                                         | `Realization` environment shells                                  |
| [`resources/`](../../../resources/README.md)                                 | `Realization` resource packs                                      |
| [`tests/`](../../../tests/)                                                  | `Proof` sets                                                      |
| `var/`                                                                       | `State`                                                           |

______________________________________________________________________

## Repo-Wide Meta Plane Layout

Initial landing layout:

```text
.config/tooling/repo/meta/
├── README.md
├── asset_kinds.toml
├── relation_types.toml
├── surface_roles.toml
└── projection_contracts.toml
```

Responsibilities:

- [`asset_kinds.toml`](../../../.config/tooling/repo/meta/asset_kinds.toml): canonical asset
  taxonomy and ID prefixes
- [`relation_types.toml`](../../../.config/tooling/repo/meta/relation_types.toml): allowed
  relation vocabulary
- [`surface_roles.toml`](../../../.config/tooling/repo/meta/surface_roles.toml): top-level and key
  subroot plane mapping
- [`projection_contracts.toml`](../../../.config/tooling/repo/meta/projection_contracts.toml): how
  DocOS, architecture views, and reports derive from canonical inputs

Non-goal for this directory:

- It must not turn into one monolithic graph dump.
- It must not absorb domain-local truth that already has a better owner.

______________________________________________________________________

## RepoOS Target In di-effect-tooling

`di-effect-tooling` is the temporary host, not the final ontology.

Target logical slices:

| Slice               | Responsibility                                         |
| ------------------- | ------------------------------------------------------ |
| `repoos.catalog`    | compile canonical inputs into queryable views          |
| `repoos.policy`     | read and validate repo meta contracts                  |
| `repoos.projection` | generate docs, diagrams, manifests, and topology views |
| `repoos.runtime`    | environment-shell and action/runtime helpers           |
| `repoos.evidence`   | proof/state collection and reporting                   |

Immediate rule:

- New repo-wide logic should land in one of these slices conceptually, even if the Python module path temporarily remains under `di_effect_tooling.repo.*`.

______________________________________________________________________

## Migration Waves

### Wave 1: Canonical Inputs

- Land the OpenSpec capability, ADR, blueprint, and [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/README.md) skeleton.
- Correct global context files that still describe the repo as a package-tier ladder.
- Freeze the new vocabulary.

### Wave 2: Compiled Views

- Add repo-meta readers and validators.
- Generate architecture and topology views from canonical inputs.
- Stop treating renderer files or ad hoc registries as truth.

### Wave 3: Policy Rewire

- Replace tier-based internal import and layer policy with asset-kind and surface-role rules.
- Reclassify [`tests/`](../../../tests/), [`examples/`](../../../examples/README.md), [`scripts/`](../../../scripts/README.md), and [`tools/`](../../../tools/README.md) in proof planning and runtime drills.

### Wave 4: Package and Tooling Split

- Use the stable ontology to split `di-effect-tooling`.
- Merge, split, or rename packages based on capability and realization boundaries instead of historical path inertia.

______________________________________________________________________

## Acceptance Bar

The design is considered successfully landed when all of the following are true:

1. No authoritative repo-wide document still treats the repository as one package-tier chain.
1. `DocOS != RepoOS` is explicit in SSOT and machine-readable control inputs.
1. `layer` is no longer used as the repo-wide umbrella term for packages, tests, tools, and docs.
1. Packages can be redefined without rewriting the ontology from raw paths.
1. Proof planning can reason about tests, examples, scripts, and tools as typed surfaces.

At that point, destructive package optimization becomes a controlled refactor instead of an architecture rewrite.
