# Design: Refine OpenSpec Taxonomy Boundaries

---

## Context

The repository already uses OpenSpec as its normative change system and already keeps live
behavioral truth under four top-level capabilities. The remaining gap is not basic layout;
it is decision quality. Today the taxonomy explains ownership at a principle level, but it
does not yet force contributors to answer three hard questions before they edit a spec:

1. What is the primary invariant changing?
1. Which sub-capability owns that invariant?
1. Is this still a sub-capability, or has it earned promotion into a new top-level surface?

There is a second boundary problem as well: the repository adds completeness checks,
artifact-path guards, and archive normalization. Those are valid local layers, but without
an explicit boundary they can be mistaken for a parallel OpenSpec workflow instead of an
additive repo policy layer.

---

## Goals / Non-Goals

**Goals:**

- make capability routing executable through a primary-invariant rule and sub-capability
  registry;

- preserve the current four top-level capability specs unless split evidence is strong;
- clarify that official OpenSpec CLI and generated local bridges stay semantically primary;
- keep the repository agent-agnostic by treating tracked `skills/` guidance as an extension
  to the official local bridge, not a replacement.

**Non-Goals:**

- adding a new top-level capability immediately;
- inventing a custom schema or replacing the built-in `spec-driven` schema;
- introducing a second archive or validation lifecycle outside official OpenSpec commands.

---

## Decisions

### 1. Keep a two-level taxonomy

The repository will keep four top-level live capabilities as the stable current-truth file
surfaces and add a harder sub-capability registry beneath them.

Why:

- it improves granularity without exploding live spec folders;
- it keeps current truth stable for contributors and tools;
- it lets the repo stay MECE under growth by routing first at the leaf level.

Alternative considered:

- split immediately into many top-level capabilities.
- Rejected because independent invariant, proof lane, and cadence have not yet been proven
  for most candidates.

### 2. Route by primary invariant, not by edited path

Every new or modified requirement will be assigned to the sub-capability whose failure mode
best matches the primary invariant being changed.

Why:

- path-based or package-based routing creates accidental taxonomy drift;
- a single-invariant rule is the simplest practical way to preserve MECE under dynamic load.

Alternative considered:

- continue using only broad capability labels plus human judgment.
- Rejected because that leaves repeated ambiguity at proposal time.

### 3. Use a split scorecard with mandatory and differentiating tests

Promotion to a new top-level capability requires three mandatory proofs:

- independent invariant;
- independent proof surface;
- independent owner or materially separate change cadence.

It also requires at least one differentiator:

- separate external contract; or
- separate failure mode, migration path, or rollback story.

Why:

- this is strict enough to prevent taxonomy sprawl;
- it still allows a clean split when a concern truly becomes independent.

Alternative considered:

- trigger promotion from volume alone, such as repeated archived changes.
- Rejected because change count is signal, not proof.

### 4. Keep official OpenSpec semantics primary

Official OpenSpec commands and generated local bridges remain the lifecycle authority.
Repository-local checks stay additive and limited to repo policy, compatibility, or legacy
cleanup.

Why:

- it avoids building a second workflow dialect;
- it keeps the repo aligned with upstream OpenSpec behavior;
- it respects the current installed CLI surface instead of assuming older or broader file
  generation behavior.

Alternative considered:

- expand repo-local scripts into a parallel authoring workflow.
- Rejected because it duplicates upstream capability and increases drift risk.

---

## Risks / Trade-offs

- More taxonomy guidance increases document density.

  - Mitigation: keep the routing rule short and put detail in boundary maps.

- Sub-capability registries can drift if they are not updated with spec changes.

  - Mitigation: treat `design.md` as the maintained boundary map and keep split or merge
    guidance there.

- Upstream OpenSpec tool output can evolve.

  - Mitigation: phrase repo docs around official commands and current generated local
    bridge behavior instead of depending on unmanaged extra files.

---

## Migration Plan

1. Update OpenSpec config, live taxonomy docs, and change templates with the new routing
   model.

1. Introduce a governance delta so the normative requirement changes land through the
   official archive flow.

1. Validate with official `openspec validate` and repo-local OpenSpec checks.
1. Archive the change so the governance spec becomes current truth and the change history is
   preserved canonically.

---

## Open Questions

None.
