# Proposal: docos-constitutional-model-20260608

## Summary

Sediment the DocOS first-principles model into existing documentation authority instead of creating
a new charter surface.

---

## Why

The documentation system already has a registry, portal, adoption contract, and operating model, but
its top-level meaning still needs a compact authority statement: DocOS is a knowledge sedimentation
system, not a directory cleanup project. The repository needs that statement in the existing
canonical surfaces so future restructuring preserves SSOT, MECE, DRY, flexibility, and extension
without adding a parallel lifecycle.

---

## What Changes

- Extend the reusable documentation operating model with first principles, audience model,
  sedimentation loop, entity budget, and SSOT/MECE/DRY tests.
- Extend the repository adoption contract with the same constitutional constraints for this repo.
- Add an OpenSpec document-lifecycle requirement that keeps the constitutional model tied to the
  existing authority set.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-constitutional-model; reuse=extend; change=DocOS canonical
  surfaces define the knowledge-sedimentation model and entity budget; facet:lifecycle=validation;
  facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Creating a new DocOS charter document.
- Replacing the registry, portal, OpenSpec workflow, or adoption contract.
- Moving documentation files in this phase.
