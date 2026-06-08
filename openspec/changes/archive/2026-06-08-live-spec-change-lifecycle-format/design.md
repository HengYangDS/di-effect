# Design: Change Lifecycle Spec Format Repair

---

## Context

`openspec/specs/change-lifecycle/spec.md` is a live capability specification. A broad policy pass
identified Markdown formatter drift in that file after other broad validation repairs had closed.
The edit does not change requirement text, scenarios, archive semantics, or task closeout behavior.

## Goals / Non-Goals

**Goals:**

- Close the formatter drift on the live `change-lifecycle` spec.
- Keep OpenSpec review evidence attached to the governed live spec surface.
- Preserve the existing official OpenSpec lifecycle and repo-local closeout checks.

**Non-Goals:**

- Do not introduce a new lifecycle rule or validation pathway.
- Do not extract a new capability or create a parallel documentation workflow.
- Do not rewrite historical archive content.

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes --skip-specs`

- Repo-local extensions retained:

  - `di-effect repo openspec check live-spec-diff`
  - `di-effect repo openspec check change-completeness`
  - `di-effect repo openspec archive-layout --check`
  - `di-effect docs format markdown`

- Rejected parallel workflow:

  - A docs-only bypass is rejected because the touched file is a live OpenSpec capability surface
    and the agent harness requires review-trigger evidence for that surface family.

## Decisions

- Extend `change-lifecycle` rather than create a new capability, because the changed surface is the
  existing lifecycle specification and the repair only records formatter hygiene.
- Archive with `--skip-specs`, because the live spec is already updated by this task and applying
  the delta again would not add semantic content.
- Keep the delta spec minimal and formatter-oriented, so it remains evidence for the touched surface
  without changing lifecycle behavior.

## Risks / Trade-offs

- Risk: A formatter-only OpenSpec change can appear broader than the implementation. Mitigation:
  proposal, design, and tasks explicitly mark lifecycle behavior as out of scope.
- Risk: Markdown links in nested delta specs can drift after archive. Mitigation: use literal path
  references in the delta where link relocation is not material.

## Migration Plan

- Format the live spec paragraph.
- Validate active OpenSpec artifacts and the changed live spec.
- Archive the change with `--skip-specs`.
- Re-run post-archive and policy checks before task closeout.

## Open Questions

- None.
