# Proposal: OpenSpec Archive Date Normalization Residual

---

## Why

After the follow-up archive normalization closeout, one older task-branch replay still introduced an
archived OpenSpec change directory with both the canonical `YYYY-MM-DD-` archive prefix and a
duplicate compact date suffix in the slug:

```text
openspec/changes/archive/2026-06-08-broad-ty-dynamic-boundaries-20260608/
```

The replay normalization behavior is now specified and implemented, but this already-promoted
historical archive directory must be corrected so the archive tree has no remaining duplicate date
suffix violations.

---

## What Changes

In scope:

- Rename the residual archived OpenSpec directory to
  `openspec/changes/archive/2026-06-08-broad-ty-dynamic-boundaries/`.
- Preserve all archived change contents unchanged.
- Validate that no archived OpenSpec directory keeps both a date prefix and duplicate compact date
  suffix.

Out of scope:

- Adding another task-branch replay mechanism beyond the already implemented normalization defense.
- Rewriting active change names.
- Removing semantic numeric tokens that are not standalone valid compact dates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-date-normalization-residual; reuse=extend;
  facet:lifecycle=archive; facet:surface=cli; facet:authority=repo-local; change=historical residual
  archive cleanup applies the existing task-branch replay normalization contract.

---

## Impact

- Affected code/tests:

  - Historical `openspec/changes/archive/` directory names only.

- Interfaces, migrations, or operational risks:

  - No runtime interface changes.
  - No archived OpenSpec content changes beyond the directory name.
