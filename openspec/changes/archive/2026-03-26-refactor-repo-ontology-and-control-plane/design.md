# Design: Refactor Repo Ontology and Control Plane

______________________________________________________________________

## Context

The repository currently mixes three different scales of architecture into one overloaded language surface:

1. `ADR-002` defines five semantic layers for `di-effect-core` only.
1. `ADR-020` and several policy files reuse `layer` or `tier` vocabulary for package and repo layout.
1. Whole-repo concerns such as docs governance, proof surfaces, runtime shells, resource packs, and generated views are still represented mainly through paths and folder names.
1. Tracked tooling defaults still carry `layered defaults` language even though they behave as action-level profile contracts.

That design has predictable failure modes. Paths become identity. Packages become architecture truth. `di-effect-tooling` accumulates unrelated repo concerns because there is no higher-order ontology for realization, proof, runtime, and control surfaces. Tests, examples, scripts, and tools remain secondary in language even when they are primary in behavior.

The repository also already demonstrates the right direction in several local domains. OpenSpec keeps live ownership direct. DocOS uses a thin control plane over distributed assets. `resources/` uses typed logical URIs rather than raw paths. Docker-first runtime and retained drills separate realization from proof. The change should therefore lift those patterns to the repo level instead of inventing a second disconnected workflow.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Define one repo-wide ontology for asset kinds, asset identity, relation types, surface roles, and projection contracts.
- Freeze `layer` language to the core semantic model and remove repo-wide dependence on a package-tier ladder.
- Make `DocOS != RepoOS` explicit so docs governance stays local while repo-wide control becomes first-class.
- Publish a concrete landing surface under `.config/tooling/repo/meta/` that future validators and generated views can consume.
- Give package, proof, script, example, tool, and resource surfaces a stable conceptual role before destructive package reshaping begins.

**Non-Goals:**

- Replacing official OpenSpec lifecycle or archive semantics.
- Replacing DocOS control objects for documentation governance.
- Bulk-moving packages or fully splitting `di-effect-tooling` in the same change.
- Introducing one giant central graph file as canonical architecture truth.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate --changes`
  - `openspec archive`

- Repo-local extensions retained:

  - live capability truth at `openspec/specs/<capability>/spec.md`
  - DocOS control plane under `docs/_meta/` for documentation-domain governance only
  - repo-wide meta plane under `.config/tooling/repo/meta/` for ontology, surface, and projection contracts
  - ADR and blueprint documents as SSOT for architectural rationale and rollout sequence
  - repository validators and generated views that compile from canonical inputs instead of becoming truth themselves

- Rejected parallel workflow:

  - a package-first architecture model was rejected because it treats storage layout as ontology and cannot describe proofs, narratives, runtime shells, or generated views cleanly
  - a single giant `architecture_graph.toml` was rejected because it recentralizes all truth into one brittle file and fights locality
  - collapsing DocOS into whole-repo metadata was rejected because documentation governance is a domain control plane, not the canonical owner of every repo asset

______________________________________________________________________

## Decisions

- Decision: Adopt a repo-wide five-plane model: `Truth`, `Rule`, `Realization`, `Proof`, `State`.
  Rationale: these planes are orthogonal, MECE, and stable under future expansion. They separate what the repo claims, what constrains it, how it is realized, how it is proved, and what runtime state it emits.
- Decision: Introduce one new capability owner, `repo-ontology-governance`, for asset kinds, asset IDs, relation types, surface roles, and projection contracts.
  Rationale: no existing live capability owns repo-wide ontology. Creating more than one new capability now would prematurely split a surface whose invariant is still singular: canonical identity and projection semantics.
- Decision: Reserve `layer` terminology for accepted semantic layers inside `di-effect-core`.
  Rationale: reusing `layer` for repo-wide package ladders collapses core semantics into storage hierarchy and creates permanent ambiguity. Repo-wide dependency rules should use typed relations between asset kinds and surface roles instead.
- Decision: Treat tracked repository tooling defaults as action profile contracts, not repository layers.
  Rationale: collaboration defaults attach to actions and their operators, not to a global architectural ladder. Naming them as action profiles keeps the contract stable when paths, packages, or proof surfaces change.
- Decision: Keep `docs/_meta/` as the documentation-domain control plane and place repo-wide ontology inputs under `.config/tooling/repo/meta/`.
  Rationale: `DocOS != RepoOS`. The docs domain must stay governable without becoming the metadata owner for packages, tests, runtime shells, or state surfaces.
- Decision: Treat top-level roots as typed surfaces, not auxiliary folders.
  Rationale: `packages/` is realization, `tests/` is proof, `examples/` is narrative realization plus proof input, `scripts/` is action, `tools/` is environment shell, `resources/` is resource-pack substrate, and `var/` is state. This classification lets proof, runtime, and package migrations compose without path folklore.
- Decision: `di-effect-tooling` becomes the temporary RepoOS kernel host and later splits logically into `catalog`, `policy`, `projection`, `runtime`, and `evidence` slices.
  Rationale: the code already lives there, but the package should be understood as a transitional host for RepoOS implementation rather than as an undifferentiated tooling bucket.
- Decision: Canonical truth stays capability-local or domain-local; generated views remain rebuildable projections.
  Rationale: one invariant, one owner, many projections keeps SSOT, DRY, and locality intact while still enabling repo-wide navigation, modeling, and validation.

______________________________________________________________________

## Risks / Trade-offs

- Risk: terminology migration will be partial for some time.
  Mitigation: freeze the new vocabulary in ADR/OpenSpec/blueprint first, then migrate policy and guide surfaces in follow-on waves.
- Risk: a new repo-meta plane adds another control surface.
  Mitigation: keep its scope narrow and explicit. It owns repo ontology and projection contracts only; docs governance remains in DocOS and change semantics remain in OpenSpec.
- Risk: `di-effect-tooling` stays overloaded during the transition.
  Mitigation: make the target split explicit now so future code movement follows stable slices instead of ad hoc accumulation.
- Risk: validators may lag the design.
  Mitigation: land the canonical inputs first, then migrate validators and generated views in separate implementation tasks rather than inventing hidden truth in the validator code.

______________________________________________________________________

## Migration Plan

- Land the new OpenSpec capability, ADR, blueprint, and `.config/tooling/repo/meta/` skeleton as canonical inputs.
- Update global context surfaces and indexes that currently describe the repo as a package-tier ladder.
- Add RepoOS readers, validators, and generated views under `di-effect-tooling` while preserving existing automation entrypoints.
- Rewrite layer and import policy from package-tier language to asset-kind and surface-role contracts.
- Rewrite tracked defaults governance from layered-defaults aliases to explicit action profile contracts while preserving compatibility entrypoints.
- Execute destructive package and tooling split waves only after the ontology and proof contracts are stable.

______________________________________________________________________

## Open Questions

- Should the first RepoOS implementation stay under `di_effect_tooling.repo.*` namespaces or adopt explicit `repoos.*` namespaces before the package split wave?
- What is the smallest safe cutover for replacing `.config/tooling/repo/internal_imports.toml` tier semantics with typed relation rules?
- Should examples eventually gain explicit narrative metadata files, or is registry and repo-meta aggregation sufficient?
