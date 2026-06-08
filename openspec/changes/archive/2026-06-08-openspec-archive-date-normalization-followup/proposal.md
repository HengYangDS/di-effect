# Proposal: OpenSpec Archive Date Normalization Follow-up

---

## Why

The previous archive-date normalization pass fixed most historical archive directories and taught
the official archive wrapper to normalize newly generated archive names. After local task-branch
closeout, additional task branches replayed older archive directories into `dev` with the same
duplicate compact date suffix pattern.

That means the archive wrapper fix is not enough: task-branch replay must also normalize archive
directory identity before it promotes integration results back to the primary branch.

---

## What Changes

In scope:

- Normalize replayed OpenSpec archive directory names inside the dedicated task-branch integration
  worktree before primary fast-forward.
- Commit that normalization as a closeout-owned integration follow-up when replayed task commits
  introduce duplicate compact date suffixes.
- Rename the remaining historical archive directories that still carry duplicate compact date
  suffixes.
- Add focused task-branch integration regression coverage and update the `change-lifecycle`
  capability spec.

Out of scope:

- Changing branch role policy or task-branch replay order outside the archive-name normalization
  step.
- Rewriting active change names.
- Removing semantic numeric tokens that are not standalone valid compact dates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-date-normalization-followup; reuse=extend;
  facet:lifecycle=archive; facet:surface=cli; facet:authority=repo-local; change=task-branch
  replay normalizes duplicate compact date archive suffixes before promotion.

---

## Impact

- Affected code/tests:

  - `di-effect repo task-branch closeout`.
  - `di-effect repo task-branch integrate`.
  - Task-branch integration workflow regression coverage.
  - Remaining historical `openspec/changes/archive/` directory names.

- Interfaces, migrations, or operational risks:

  - Closeout can add one generated integration commit when replayed commits carry stale archive
    directory names.
  - The generated commit is bounded to `openspec/changes/archive/` directory renames.
