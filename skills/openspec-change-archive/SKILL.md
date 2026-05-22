---
name: openspec-change-archive
description: Finalize an OpenSpec change through the official archive lifecycle, then validate archive layout and live-spec scope integrity. Use when a change is implemented and ready to move out of the active set.
---

# OpenSpec Change Archive

Archive a completed change with official OpenSpec semantics first, then validate archive layout and
live-spec scope integrity.

## Workflow

1. Select the change.

   - Use the explicit slug when provided.
   - Otherwise inspect `openspec list --json` and choose from active changes only.

1. Review completion state.

   - Run `openspec status --change <slug> --json`.
   - Read `tasks.md` and confirm whether all checkboxes are complete.

1. Decide whether spec updates should be applied during archive.

   - Default: archive without `--skip-specs` so official spec materialization runs.
   - Use `--skip-specs` only when live specs are already synced or the change is doc, tooling, or
     workflow-only.

1. Run the official archive command.

   - Run `openspec archive <slug> --yes`, or `di-effect repo openspec official archive <slug> --yes`
     when staying inside the repo command plane.
   - If step 3 requires it, add `--skip-specs`.

1. Validate the archive shape and live-spec scope.

   - Run `di-effect repo openspec archive-layout --check`.
   - Run `di-effect repo openspec check live-spec-diff`.
   - Re-run the relevant validation or drill commands if the archive affects current-truth docs,
     taxonomy, or evidence.

---

## Guardrails

- Do not manually move change folders; let official `openspec archive` own lifecycle transitions.
- Do not refer to `di-effect repo openspec archive-change`; that wrapper is not a current command
  surface.
- Do not use `--skip-specs` by default; it is a safety valve for already-materialized or non-spec
  changes.
- Keep archive decisions evidence-based: if you skip spec sync, be able to point to the live spec
  updates or explain why no live spec update is required.
- Treat every live spec edit as scoped evidence: each changed `openspec/specs/<capability>/spec.md`
  must have a changed delta at `openspec/changes/*/specs/<capability>/spec.md`.
- Stop when `openspec status` says tasks or required artifacts remain incomplete; return to apply or
  propose mode instead of archiving around the official lifecycle.

## References

No bundled references. Keep this skill inline-only because archive-specific state comes from
official `openspec status` and the active change artifacts.
