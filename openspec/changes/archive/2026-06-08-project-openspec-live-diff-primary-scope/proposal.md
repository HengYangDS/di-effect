# Proposal: OpenSpec Live Diff Primary Scope

---

## Why

`live-spec-diff` is a task and promotion guard, but primary `dev` can be many local commits ahead of
`origin/dev`. Comparing primary against its upstream treats all local history as the current changed
surface and can report stale scenario-removal issues that belong to separate completed work.

The primary checkout should only check live spec working-tree, index, and untracked changes. Task
branches should continue comparing against `dev`.

---

## What Changes

In scope:

- Make `live-spec-diff` return no base range when the current branch is primary `dev`.
- Preserve `dev` fallback for `task/*` branches without upstreams.
- Add focused regression coverage and update the accepted `openspec-validation` spec.

Out of scope:

- Changing task branch live-spec-diff behavior.
- Changing official OpenSpec validation.
- Reclassifying historical archive or scenario-removal diagnostics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-live-diff-primary-scope; reuse=extend;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local; change=primary dev
  live-spec-diff checks exclude upstream history while task branches keep dev as their base.

---

## Impact

- Affected code/tests:

  - `di-effect repo openspec check live-spec-diff`.
  - Focused live-spec-diff base-ref tests.
  - The `openspec-validation` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - Primary `dev` final gates no longer fail on unrelated local history.
  - Task branches still compare against `dev` for closeout readiness.
