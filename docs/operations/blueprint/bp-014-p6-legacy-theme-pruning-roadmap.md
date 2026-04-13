# P6 Document Governance: planning/02 Theme Pruning Roadmap

- **Status**: Frozen
- **Last Updated**: 2026-03-19

## Goal

1. Converge `docs/planning/02` from "mixed historical and current narrative" to "executable entry points + historical archive boundary."
1. Preserve migration traceability value while preventing historical terminology from being misread as current control-plane truth.

______________________________________________________________________

## Pruning Principles

1. One topic, one authoritative entry: only one current operational entry is retained per topic; other documents become historical notes or archives.
1. Explicit historical semantic marking: any document containing legacy runtime terminology must have a `Canonical Override` and historical note.
1. Progressive deletion: mark first, then sink to archive; avoid knowledge gaps from one-time deletion.

______________________________________________________________________

## First Batch Grouping (Baseline Marking Completed)

1. `04-enterprise-agentic-full-picture-blueprint.md`
1. `07-enterprise-agentic-master-execution-plan.md`
1. `10-authority-lock-gitlab-single-master-plan.md`
1. `13-information-architecture-canonicalization-plan.md`

These four documents have been uniformly supplemented with:

1. `Canonical Override` paragraphs.
1. Explicit notes that "legacy runtime terminology is historical residual only."

______________________________________________________________________

## Second Batch Actions (Executed)

1. Topic mapping:

   - `07` sunk from historical overview body to archive
   - `04/10/13` converged to archive
   - `planning/02` retains only the final index entry and archive mapping

1. Structural convergence:

   - Each document uniformly received a `Current Authority` pointer at the top, pointing to the corresponding blueprint section
   - Uniformly added "exit conditions": when the document can be sunk from `planning/02` to archive

1. Archive window:

   - When the same topic has a complete runbook + evidence in the blueprint directory, the corresponding `planning/02` document is marked as `Archive Candidate`

______________________________________________________________________

## Second Batch Execution Snapshot (2026-03-19)

Completed:

1. All four `planning/02` documents (`04/07/10/13`) received `Current Authority` top pointers.
1. All four documents received `Archive Candidate` metadata and exit condition paragraphs.
1. [`docs/planning/cutover/README.md`](../../planning/cutover/README.md) received a new Wave-2 mapping table and was updated to four `Archived (Finalized)` entries.
1. New archive candidate execution checklist added:
   [`bp-015-p6-legacy-archive-candidate-queue.md`](./bp-015-p6-legacy-archive-candidate-queue.md), for batch execution and rollback.
1. First round archive apply completed:
   `04/10/13` body sunk to [`docs/planning/ecosystem/archive/`](../../planning/ecosystem/archive/);
   `planning/02` briefly retained pointer documents for transition in this batch.
1. Second round archive apply completed:
   `07` body sunk to [`docs/planning/ecosystem/archive/`](../../planning/ecosystem/archive/);
   `planning/02` simultaneously converted to pointer documents for transition in this batch.
1. Third round cleanup completed:
   `planning/02` pointer documents for `04/07/10/13` directly removed;
   active entry points unified to blueprint authoritative documents and `00/02_ARCHIVE` archive documents.

Ongoing items:

1. Blueprint runbook/evidence continues to be reviewed and archive mapping converged to long-term stable state.
1. New topics added to `planning/02` going forward default to the "no pointer observation period" path unless there is an explicit risk exemption.

______________________________________________________________________

## Acceptance Criteria

1. The `planning/02` directory contains no legacy runtime terminology documents without historical attribution.
1. `run_doc_checks_fast` and `run_policy --mode fast --changed-only` all green.
1. Each pruning batch has a change record and rollback path.

______________________________________________________________________

## Rollback Strategy

1. Document governance makes only incremental changes; rollback by batch.
1. If reference breakage occurs, prioritize restoring the entry index; do not roll back governance notes that have already passed gates.
