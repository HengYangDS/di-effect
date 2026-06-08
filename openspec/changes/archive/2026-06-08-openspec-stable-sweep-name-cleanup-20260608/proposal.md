# Proposal: openspec-stable-sweep-name-cleanup-20260608

## Why

The active dependency sweep change used an unstable version-posture token in its folder name and
subject identity. The semantic-naming gate treats that token as unstable identity language, so the
active OpenSpec workspace could not pass the governance check even though the dependency sweep
itself remains legitimate active work.

---

## What Changes

- Rename the active dependency sweep change folder to a stable-version identity.
- Update the change title, capability subject, task title, design title, and delta scenario label to
  use stable-version language.
- Keep the dependency sweep active because its final remote-CI closeout task is still incomplete.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-stable-sweep-name-cleanup-20260608; reuse=extend;
  change=active OpenSpec change identities use stable semantic tokens and do not preserve unstable
  version-posture terms in folder names; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

---

## Non-Goals

- Completing or archiving the dependency sweep change.
- Changing dependency versions or generated dependency projections.
