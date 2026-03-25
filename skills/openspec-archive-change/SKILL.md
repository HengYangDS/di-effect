---
name: openspec-archive-change
description: Finalize a completed OpenSpec change through the official archive lifecycle, then apply any repository-local closeout rules that are explicitly defined. Use when a change is implemented and ready to merge into live specs.
---

# OpenSpec Archive Change

Archive through the official CLI first. Treat any repository-specific cleanup as additive
post-processing only.

## Workflow

1. Select the target change explicitly.
1. Inspect `openspec status --change <slug> --json` and the task checklist so warnings are
   visible before closeout.
1. Run the official archive command:
   `openspec archive <slug> --yes`
1. Confirm that live specs were updated and the change moved beneath
   `openspec/changes/archive/`.
1. If the repository defines a documented closeout wrapper or archive normalizer, run it
   after the official archive succeeds.
1. Re-run any focused validation that proves archive-side policy remains canonical.

## Guardrails

- Never replace the official archive command with manual file moves.
- Do not invent alternate active/archive trees.
- Keep repository cleanup thin: normalize residue, sync archive-local tasks, or fix
  compatibility artifacts only after the official lifecycle has completed.
- If tasks are incomplete or warnings remain, surface them before archiving and get an
  explicit decision.
