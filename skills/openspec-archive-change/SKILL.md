---
name: openspec-archive-change
description: Finalize an OpenSpec change through the official archive lifecycle and repo-local closeout wrapper. Use when a change is implemented and ready to move out of the active set.
---

# OpenSpec Archive Change

Archive a completed change with official OpenSpec semantics first, then apply the repository's archive cleanup.

## Workflow

1. Select the change.

   - Use the explicit slug when provided.
   - Otherwise inspect `openspec list --json` and choose from active changes only.

1. Review completion state.

   - Run `openspec status --change <slug> --json`.
   - Read `tasks.md` and confirm whether all checkboxes are complete.

1. Decide whether spec updates should be applied during archive.

   - Default: archive without `--skip-specs` so official spec materialization runs.
   - Use `--skip-specs` only when live specs are already synced or the change is doc, tooling, or workflow-only.

1. Prefer the repo-local wrapper for closeout.

   - Run `python -m scripts.maintenance.archive_openspec_change <slug> --yes`.
   - If step 3 requires it, add `--skip-specs`.

1. Re-run the relevant validation or drill commands if the archive affects current-truth docs, taxonomy, or evidence.

---

## Guardrails

- Do not manually move change folders; let official `openspec archive` own lifecycle transitions.
- Do not use `--skip-specs` by default; it is a safety valve for already-materialized or non-spec changes.
- Keep archive decisions evidence-based: if you skip spec sync, be able to point to the live spec updates or explain why no live spec update is required.
