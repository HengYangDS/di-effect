# Proposal: Package Topology Core Convergence

---

## Why

The terminal architecture states that package topology is derived from the DI-Effect grammar, but
maintainers still need an operational placement matrix for the current physical packages. Without
that matrix, broad package work can regress into wrapper shells, move-only rewrites, or technology
families that look clean while retaining multiple execution dialects.

This change adds the missing package convergence authority for Python 3.12+ terminal work.

---

## What Changes

In scope:

- Add BP-039 as the package topology and DI-Effect core convergence blueprint.
- Register BP-039 in the active blueprint authority chain.
- Add package-isolation requirements that bind physical package roles, package moves, governance
  runtime placement, parser shells, adapters, tooling, and new package admission to the DI-Effect
  grammar.

Out of scope:

- No package split, merge, rename, or file move.
- No new package creation.
- No runtime migration implementation.
- No dependency metadata change.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `package-isolation`: subject=package-topology-core-convergence; reuse=extend; change=add current
  physical package role matrix and DI-Effect topology migration gates;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:authority=repo-local;
  facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs:

  ```text
  docs/operations/blueprint/README.md
  docs/operations/blueprint/bp-039-package-topology-core-convergence.md
  ```

- Affected specs:

  ```text
  openspec/specs/package-isolation/spec.md
  ```

- Operational risk:

  - Low. This is a docs/spec authority change only.
  - It prevents premature package movement rather than activating movement.
