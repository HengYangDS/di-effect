# Proposal: OpenSpec Archive Date Normalization

---

## Why

Recent OpenSpec archives carry the official archive date prefix and also retain compact date tokens
from active change names, such as `2026-06-08-example-20260608`. That duplicates temporal identity
inside the archive path and makes historical archive names noisier than the canonical
`YYYY-MM-DD-slug` shape.

---

## What Changes

In scope:

- Normalize newly created archive directory names after successful official archive execution.
- Reject archived change directory names that retain independent compact date segments in the slug
  portion.
- Rename historical archive directories that already carry the duplicate compact date segment.
- Add focused regression coverage and update the `change-lifecycle` capability spec.

Out of scope:

- Changing official upstream OpenSpec CLI semantics.
- Renaming active change folders.
- Removing semantic numeric tokens such as `python312`, `python314`, or `arm64`.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-date-normalization; reuse=extend;
  facet:lifecycle=archive; facet:surface=cli; facet:authority=repo-local; change=official archive
  closeout strips redundant compact date slug segments before repo-local guards run.

---

## Impact

- Affected code/tests:

  - `di-effect repo openspec official archive`.
  - `di-effect repo openspec archive-layout`.
  - Focused OpenSpec wrapper and archive-layout regression tests.
  - Historical `openspec/changes/archive/` directory names.

- Interfaces, migrations, or operational risks:

  - Existing links that directly mention renamed archive directories must be updated by the same
    tracked change.
  - The runtime normalizer is bounded to archive directories created by the current archive
    invocation.
