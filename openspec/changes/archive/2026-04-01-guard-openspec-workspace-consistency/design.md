# Design: Guard OpenSpec workspace consistency

______________________________________________________________________

## Decision

Implement one package-owned workspace-consistency helper and reuse it from
`check_openspec_change_completeness` instead of creating a parallel OpenSpec lifecycle check.

______________________________________________________________________

## Rationale

Two states need different handling:

1. impossible steady states should fail
1. legitimate closeout transitions should remain non-blocking but explicit

The steady-state failure is narrow and objective: one change slug cannot be both active and
archived at the same time. That violates the canonical lifecycle model and should fail the
existing completeness gate.

The post-archive workspace transition is different. During a valid archive commit, the working
tree can already contain only archive paths while official `openspec list` correctly reports no
active changes. Failing that state would reject canonical archive commits. The right behavior is
diagnostic clarity, not a new blocker.

______________________________________________________________________

## Design Choices

### Reuse The Existing Completeness Gate

- keep `check_openspec_change_completeness` as the single repo-local entrypoint for active-set
  completeness and workspace-facing OpenSpec change diagnostics
- move workspace state derivation into a package helper so the script stays thin and the logic is
  reusable from future OpenSpec reporting surfaces

### Hard-Fail Only Impossible Steady States

- detect active slugs from `openspec/changes/<slug>/`
- detect archived slugs from canonical `openspec/changes/archive/<date-slug>/`
- fail when the same slug appears in both sets

### Diagnose, Do Not Block, Pending Closeout Mutations

- inspect changed paths from the current workspace under
  [`openspec/changes/`](../README.md)
- ignore top-level control docs such as [`openspec/changes/README.md`](../README.md),
  [`openspec/changes/template.md`](../template.md), and
  [`openspec/changes/archive/README.md`](../archive/README.md)
- when no active changes remain but lifecycle paths are still dirty, emit a skip diagnostic that
  explains the workspace is already in post-archive state before commit

______________________________________________________________________

## Validation Plan

- unit-test the helper against duplicate-slug and pending-closeout fixtures

- unit-test `check_openspec_change_completeness` for:

  - duplicate-slug failure
  - empty active set with pending lifecycle mutations
  - clean empty active set

- re-run targeted OpenSpec validation and the affected unit tests before archive
