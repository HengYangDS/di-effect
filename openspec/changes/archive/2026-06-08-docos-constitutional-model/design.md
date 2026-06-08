# Design: docos-constitutional-model-20260608

## Decision

Use existing canonical surfaces as the constitutional layer:

- `documentation-operating-model.md` owns the reusable model.
- `documentation-system-adoption.md` owns the repository-specific adoption contract.
- `document-lifecycle` OpenSpec owns validation semantics.

## Rationale

Creating a separate DocOS constitution would duplicate the adoption contract and create another
authority surface to reconcile. The better design is compression: make existing authority surfaces
state the missing first-principles rules directly, then let portal pages and generated views route
to those surfaces.

## Boundaries

- This phase changes doctrine and validation semantics only.
- It does not relocate files, archive documents, or add generated views.
- Subsequent phases may use this model to classify stale, duplicate, or misplaced documentation.
