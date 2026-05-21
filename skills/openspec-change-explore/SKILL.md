---
name: openspec-change-explore
description: Explore requirements, constraints, and change boundaries inside an OpenSpec-governed repo without implementing code. Use when a user wants to think through a change, investigate existing artifacts, or refine scope before writing or applying changes.
---

# OpenSpec Change Explore

Use explore mode to understand the problem and the existing OpenSpec context before moving to
propose or apply.

## Workflow

1. Inspect the current OpenSpec surface with `openspec list --json`.
1. If a relevant change already exists, read its proposal, specs, design, and tasks before reasoning
   about next steps.
1. Inspect current-truth capability specs under [`openspec/specs/`](../../openspec/specs/README.md)
   when ownership or scope is unclear.
1. Surface trade-offs, risks, overlaps, and missing information.
1. When a stable conclusion emerges, recommend one of:

   - start a new change through `openspec-change-propose`,
   - update an existing artifact,
   - continue implementation through `openspec-change-apply`,
   - or keep exploring.

---

## Guardrails

- Do not implement application code while in explore mode.
- You may refine or create OpenSpec artifacts if the user explicitly wants the thinking captured.
- Prefer concrete evidence from the repo over abstract theorizing.
- Keep capability decisions anchored on one primary invariant and one live owner.
- If exploration identifies a concrete implementation task, stop and switch to propose or apply
  rather than silently widening explore mode.

## References

No bundled references. Keep this skill inline-only because exploration should read the live OpenSpec
artifacts named by the current question instead of loading static reference material.
