# Proposal: Terminal Architecture Canonical Blueprint

---

## Why

BP-034 already absorbs the retired extraction terminal material in detail, but it is intentionally
large. The repository still needs a compact authority surface that agents, maintainers, and future
OpenSpec cycles can use as the first-read terminal contract without re-litigating framework
selection, IR breadth, dual rails, package topology, current-vs-target wording, or DI-Effect style
convergence.

Without that compact contract, future slices can regress into local framework adoption, prose-only
target claims, or package movement that does not delete a parallel execution dialect.

---

## What Changes

In scope:

- Add BP-035 as the canonical terminal architecture blueprint.
- Register BP-035 in the active blueprint authority chain.
- Add an architecture-modeling requirement that makes the canonical blueprint the compact
  current-vs-target boundary and makes BP-034 the expanded design reference.
- Record that future architecture work must route through OpenSpec cycles and local closeout.

Out of scope:

- No framework promotion or dependency addition.
- No package movement.
- No claim that target systems such as Pants, Dagger, SeaTunnel, DolphinDB, Temporal, OpenMetadata,
  OpenLineage, MLflow, Zarr/Icechunk, or Rust native hot paths are current production support.
- No resurrection or bulk merge of extraction corpus.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `architecture-modeling`: subject=terminal-architecture-canonical-blueprint; reuse=extend;
  change=add compact terminal blueprint authority and current-vs-target modeling rule;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:authority=repo-local;
  facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs:

  ```text
  docs/operations/blueprint/README.md
  docs/operations/blueprint/bp-035-terminal-architecture-canonical-blueprint.md
  ```

- Affected specs:

  ```text
  openspec/specs/architecture-modeling/spec.md
  ```

- Operational risk:

  - Low. This is an authority and modeling change only.
  - The main risk is overclaiming target frameworks as implemented support, so the blueprint and
    spec explicitly prohibit that wording.
