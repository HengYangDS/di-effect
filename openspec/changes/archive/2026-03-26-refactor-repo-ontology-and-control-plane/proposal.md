# Proposal: Refactor Repo Ontology and Control Plane

______________________________________________________________________

## Why

The repository currently uses several overlapping architecture vocabularies for different scales of
the system. `ADR-002` defines five semantic layers for `di-effect-core`, while `ADR-020`,
`openspec/config.yaml`, and `.config/tooling/repo/internal_imports.toml` reuse `layer` or `tier`
language as if packages, tests, examples, scripts, tools, and docs all fit into one global ladder.
That creates semantic aliasing: packages become architecture owners, `di-effect-tooling` absorbs
unrelated roles, and important repo surfaces are treated as auxiliary folders instead of first-class
design objects.

The repository already contains the right local design patterns. OpenSpec keeps one live owner per
capability. DocOS proves that distributed assets can be governed through a thin control plane.
`resources/` already uses logical identities instead of raw paths. Docker-first runtime and retained
proof drills already separate realization from evidence. What is missing is a repo-wide ontology and
control plane that composes those patterns under one invariant: one invariant, one owner, many
derived projections.

______________________________________________________________________

## What Changes

In scope:

- Introduce a new repo-wide capability for canonical asset kinds, asset identities, relation types,
  top-level surface roles, and projection contracts.
- Reclassify repo roots by plane (`Truth`, `Rule`, `Realization`, `Proof`, `State`) instead of by
  one package-tier chain.
- Reserve `layer` terminology for accepted `di-effect-core` semantic layers and replace repo-wide
  package-tier language with typed surface and relation language.
- Treat packages as realization assemblies and modules rather than as repository architecture truth.
- Treat `tests/`, `examples/`, `scripts/`, and `tools/` as typed proof, narrative, action, and
  environment-shell surfaces rather than auxiliary directories.
- Keep DocOS as the docs-domain control plane and add the repo-wide meta plane under
  `.config/tooling/repo/meta/`.
- Publish the initial RepoOS landing artifacts: OpenSpec change, ADR, blueprint, and repo-meta
  skeleton.

Out of scope:

- Bulk package moves, code extraction, or destructive package renames in the same change.
- Replacing official OpenSpec lifecycle semantics or replacing DocOS with a second documentation
  workflow.
- Introducing one giant central graph file as canonical architecture truth.
- Rewriting every proof lane, registry, or validator in the same implementation batch.

______________________________________________________________________

## Capabilities

### New Capabilities

- `repo-ontology-governance`: primary invariant=repo asset identity and projection semantics are
  canonical and path-independent; reason=no existing live capability owns repo-wide asset kinds,
  relation types, top-level surface roles, and the boundary between canonical truth and derived
  projections across packages, docs, rules, skills, tests, examples, scripts, tools, resources, and
  `var`

### Modified Capabilities

- `architecture-modeling`: change=make architecture renderers and model files derived views over the
  repo ontology control plane instead of treating a renderer file as the only architecture truth;
  facet:surface=docs,schema; facet:lifecycle=authoring,validation
- `defaults-governance`: change=govern tracked repository tooling defaults as explicit action
  profile contracts instead of layered-defaults aliases so action semantics stay stable when repo
  structure changes; facet:surface=cli,docs,schema; facet:lifecycle=authoring,validation
- `layer-direction`: change=reserve `layer` for accepted core semantic layers and govern repo-wide
  dependency direction through typed asset and surface relations rather than one package-tier
  ladder; facet:surface=docs,schema; facet:lifecycle=authoring,validation
- `package-isolation`: change=treat packages as realization assemblies and modules with explicit
  install and dependency contracts while decoupling repository architecture truth from package
  paths; facet:surface=docs,schema; facet:lifecycle=authoring,validation
- `document-lifecycle`: change=keep `docs/_meta` as the documentation-domain control plane and route
  repo-wide ontology and control inputs to `.config/tooling/repo/meta/` without collapsing DocOS
  into RepoOS; facet:surface=docs,schema; facet:lifecycle=authoring,validation
- `proof-lane-execution`: change=classify tests, examples, scripts, and tools as explicit proof,
  narrative, action, and environment-shell surfaces so proof lanes compose from declared contracts
  instead of auxiliary-directory heuristics; facet:surface=cli,docs,schema;
  facet:execution=host,container; facet:lifecycle=validation,runtime

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/internal_imports.toml`
  - [.config/tooling/repo/meta/](../../../../.config/tooling/repo/meta)
  - [openspec/config.yaml](../../../config.yaml)
  - [openspec/specs/architecture-modeling/spec.md](../../../specs/architecture-modeling/spec.md)
  - [openspec/specs/defaults-governance/spec.md](../../../specs/defaults-governance/spec.md)
  - [openspec/specs/layer-direction/spec.md](../../../specs/layer-direction/spec.md)
  - [openspec/specs/package-isolation/spec.md](../../../specs/package-isolation/spec.md)
  - [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
  - [openspec/specs/proof-lane-execution/spec.md](../../../specs/proof-lane-execution/spec.md)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
  - [tests/](../../../../tests)
  - [examples/](../../../../examples)
  - [scripts/](../../../../scripts)
  - [tools/](../../../../tools)
  - [`docs/adr/README.md`](../../../../docs/adr/README.md)
  - [docs/operations/blueprint/](../../../../docs/operations/blueprint)

- Interfaces, migrations, or operational risks:

  - Existing package-tier and layer vocabulary will remain temporarily in some policy and guide
    surfaces until follow-on migrations complete.
  - `di-effect-tooling` will remain the temporary host of RepoOS implementation slices until
    package-level split waves complete.
  - Validators and generated views will need a staged cutover so the new repo-meta plane can become
    authoritative without breaking active automation.
