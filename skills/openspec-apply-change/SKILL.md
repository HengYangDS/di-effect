---
name: openspec-apply-change
description: Implement an OpenSpec change through the official apply workflow and current tasks. Use when a user wants to start implementation, continue a change, or execute the remaining checklist safely.
---

# OpenSpec Apply Change

Use the official OpenSpec apply contract to determine what context must be read before
editing code or docs.

## Workflow

1. Select the change.
1. If the user names a change, use it.
1. Otherwise inspect `openspec list --json` and infer only when the target is truly unambiguous.
1. Run `openspec instructions apply --change <slug> --json`.
1. Read every file listed by the apply instruction payload before editing anything.
1. Use the apply payload to understand current progress, remaining tasks, and blockers.
1. Implement pending tasks in a narrow, verifiable order.
1. Update task checkboxes as work completes.
1. Keep any repository-specific `## Status` block synchronized with the checklist.
1. Re-run focused validation as each coherent batch of work lands.
1. Pause when requirements are unclear, when design constraints are violated, or when
   the change needs artifact updates before more implementation.

## Guardrails

- Let `openspec instructions apply` define the working set; do not assume fixed file names.
- Keep changes minimal and task-scoped.
- If implementation changes scope, update proposal, specs, or design before continuing.
- If all tasks are complete, stop implementing and move to archive mode.
