# Proposal: openspec-archive-layout-normalization

## Summary

Complete archive-layout normalization by letting the repo-local archive-layout owner rename existing
archive directories whose slug repeats a compact date segment, then apply that owner to the current
archive backlog.

---

## Why

Final batch validation found several archived OpenSpec directories such as
`2026-06-08-example-20260608`. The validation rule already knows the canonical target name, but
`di-effect repo openspec archive-layout --apply` only removed empty legacy buckets and could not
perform the safe rename. Without owner-backed apply semantics, maintainers would have to hand-rename
historical archive directories.

---

## What Changes

- Extend `di-effect repo openspec archive-layout --apply` to rename archive directories through the
  existing canonical archive identity helper.
- Leave conflicting target names untouched so the validation check remains the safety gate.
- Normalize current archived change directories that repeat compact date segments.
- Keep docs changed-only policy from falling back to a full reference-label scan when the changed
  scope contains no docs Markdown targets.
- Classify the existing OpenSpec archive identity helper in the module dependency contract so
  archive-layout CLI imports resolve through the canonical OpenSpec spec scope.
- Add focused regression coverage for archive directory rename apply behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-layout-normalization; reuse=extend;
  change=archive-layout apply can normalize historical archive directory identity through the
  existing canonical archive-name helper; facet:lifecycle=archive; facet:surface=cli;
  facet:authority=repo-local
- `document-lifecycle`: subject=docs-changed-scope-reference-label-empty-targets; reuse=extend;
  change=docs changed-only policy disables semantic reference-label checks when the scoped docs
  Markdown target set is empty instead of widening to a full docs scan; facet:lifecycle=validation;
  facet:surface=docs,cli; facet:authority=repo-local

---

## Non-Goals

- Changing upstream OpenSpec archive semantics.
- Renaming active change folders.
- Rewriting archive contents beyond directory paths changed by Git moves.
- Removing semantic numeric tokens that are not valid standalone compact dates.
- Adding a separate module scope just for archive identity naming.
