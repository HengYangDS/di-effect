# Proposal: Import Style Task Convergence

---

## Why

A protected-branch pre-push run found that the task-convergence test imported a concrete module
namespace through its parent package projection. That style bypasses the repo's strict import-style
contract and delayed the failure until publication of the combined unpublished `dev` range.

## What Changes

- Repair the task-convergence test to import the awareness task-report module through its concrete
  full module path.
- Remove a private completion-claims passthrough helper that only forwarded to the canonical
  `git_ref_exists` callable.
- Add a bounded proof-lane scenario so the import-style gate records this regression class as part
  of strict branch publication, and another scenario so convergence-shape proof records the
  passthrough class.

## Non-Goals

- No import-style checker rewrite.
- No behavior change to task convergence, awareness reports, or completion claims.
- No broader cleanup of unrelated test imports.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=task-convergence-import-style; reuse=extend; change=strict push
  import-style proof covers concrete module namespace imports used by task-convergence tests, and
  convergence-shape proof covers completion-claim passthrough helpers.
