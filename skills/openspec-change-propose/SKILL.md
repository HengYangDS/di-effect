---
name: openspec-change-propose
description: Create a new OpenSpec change with official scaffolding and enough artifacts to become apply-ready. Use when a user wants to describe a change and get proposal, specs, design, and tasks into shape quickly.
---

# OpenSpec Change Propose

Create or continue a change through the official authoring surfaces and the project's active schema
instructions.

## Workflow

1. Identify the change slug.

   - Use the explicit kebab-case slug when provided.
   - Otherwise derive one from the user's request only after the scope is clear enough.

1. Create the change if it does not already exist.

   - Run `openspec new change <slug>`.

1. Read current artifact state.

   - Run `openspec status --change <slug> --json`.
   - Use the reported schema and artifact statuses rather than assuming a fixed workflow.

1. Generate artifacts in dependency order.

   - For each needed artifact, run `openspec instructions <artifact> --change <slug> --json`.
   - Read dependency artifacts before drafting the next one.
   - Use the returned template, rules, and instruction text as constraints for the file you write.

1. Keep going until the change is apply-ready.

   - For this repository that normally means `proposal.md`, at least one delta spec, `tasks.md`, and
     `design.md` when policy requires it.

1. Finish by re-running `openspec status --change <slug> --json` and summarizing what is ready for
   implementation.

---

## Guardrails

- Official `openspec instructions` output is the source of truth for artifact order and content
  constraints.
- Do not copy raw `context` or `rules` blocks into the artifact body.
- If the right capability owner is unclear, pause and resolve the primary invariant before drafting
  delta specs.
- If a change already exists with the same slug, continue it deliberately instead of silently
  overwriting it.
- If CLI status or instruction payloads conflict with remembered repo conventions, the CLI payload
  wins until the schema or artifact is repaired.

## References

No bundled references. Keep this skill inline-only because official `openspec status` and
`openspec instructions` payloads provide the detailed workflow state at execution time.
