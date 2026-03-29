# Proposal: Refine OpenSpec Taxonomy Boundaries

---

## Why

The current `openspec/specs/` taxonomy is directionally correct but still too coarse to
stay MECE under dynamic change load. Contributors can see the four live capabilities, but
they do not yet have a hard rule for how to route requirements, when to split, and where
official OpenSpec semantics stop and repo-local policy begins.

---

## What Changes

In scope:

- harden the live taxonomy around explicit sub-capability routing, a primary-invariant
  decision rule, and a split or merge scorecard;

- clarify that official OpenSpec CLI surfaces and generated local bridges remain the
  semantic source of truth, while repo-local checks stay additive;

- update OpenSpec config and templates so future changes carry routing intent instead of
  implicit category guesses.

Out of scope:

- introducing new top-level live capabilities in this change;
- replacing official OpenSpec CLI behavior with repo-local scripts;
- tracking generated `.codex/` bridge state in git.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: taxonomy-governance and official-surface-reuse rules are tightened so
  dynamic routing, split criteria, and local-vs-official boundaries become explicit.

---

## Impact

- Affected docs:

  - [openspec/config.yaml](../../../config.yaml)
  - [openspec/specs/README.md](../../../specs/README.md)
  - supporting capability boundary docs under [openspec/specs/](../../../specs)
  - [openspec/changes/README.md](../../README.md)
  - [openspec/changes/template.md](../../template.md)

- Affected live spec:

  - [OpenSpec governance-oriented spec group](../../../specs/README.md#governance-oriented) via archive from this change

- Risks or migrations:

  - contributors must describe primary invariant and sub-capability more explicitly in
    future OpenSpec proposals.
