---
name: openspec-apply-change
description: Implement an OpenSpec change through the official apply workflow and current tasks. Use when a user wants to start implementation, continue a change, or execute the remaining checklist safely.
---

# OpenSpec Apply Change

Use the official OpenSpec apply contract to determine what must be read before editing code or docs.

## Workflow

1. Select the change.

   - Use the user-provided slug when explicit.
   - Otherwise inspect `openspec list --json` and infer only when the target is truly unambiguous.

1. Read change state and instructions.

   - Run `openspec status --change <slug> --json`.
   - Run `openspec instructions apply --change <slug> --json`.

1. Read every file listed in the apply instruction `contextFiles` payload before editing.
1. Show current progress.

   - Report schema, completed tasks, remaining tasks, and any instruction text from the CLI payload.

1. Implement pending tasks in a narrow, verifiable order.

   - Keep changes scoped to the next coherent batch of work.
   - Update task checkboxes as each batch completes.
   - Keep any repository-specific `## Status` block synchronized with checkbox counts.

1. Re-run focused validation after each coherent batch.
1. When every task is complete, stop implementing and move to archive mode.

---

## Guardrails

- Let `openspec instructions apply` define the working set; do not assume fixed file names.
- Pause when requirements are unclear, when design constraints are violated, or when the change
  needs artifact updates before more implementation.
- If implementation changes scope, update proposal, specs, or design before continuing.
- Do not keep coding once the change is already complete; archive it instead.
- If CLI status, instruction context, and local memory disagree, re-read the artifact named by the
  CLI payload and treat the payload as authoritative.

## References

No bundled references. Keep this skill inline-only because official `openspec instructions apply`
payloads supply the context files and remaining work for each active change.
