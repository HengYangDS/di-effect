# Design

---

## Boundary

`example_docs.py` is part of the workflow execution examples projection surface. It sits beside
`example_catalog.py`, which is already owned by `mod:di-effect-tooling.workflow.execution`. Adding
the helper to that existing scope preserves the current ownership boundary and keeps docs automation
as a consumer of the catalog projection renderer.

## Dependency Direction

`mod:di-effect-tooling.docs` already allows dependency on
`mod:di-effect-tooling.workflow.execution`. The strict policy failure was therefore not an
unauthorized edge; it was an undefined target scope. The fix updates the target scope classification
instead of adding a new docs-to-workflow exception.

## Proof

Focused proof runs the module dependency contract check for the auto-block renderer and the default
module contract loading test.
