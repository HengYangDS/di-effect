# Proposal: resolve-design-prep-planning-archive

---

## Why

The design-prep triage queue still contains planning archive paths from the retained quarry. These
paths are useful as historical evidence, but the current planning index already says archived
planning conflicts resolve in favor of the active operations blueprint set.

Closing this narrow family through tracked resolution decisions keeps the remaining design-prep
queue focused on material that may still require implementation, without copying historical planning
packets back into `dev`.

---

## What Changes

In scope:

- Add rejected resolution decisions for retained `docs/planning/archive/` quarry paths.
- Add rejected resolution decisions for retained `docs/planning/archive/` quarry paths.
- Record the planning-archive pack in the terminal absorption note.
- Verify that design-prep terminal and triage reports close the affected entries.

Out of scope:

- Changing current planning or blueprint authority.
- Copying historical planning files from the retained design-prep worktree.
- Resolving non-archive `planning_doc` entries.
- Deleting the retained design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-planning-archive-resolution; reuse=extend;
  change=tracked design-prep resolution decisions close historical planning archive terminal entries
  as evidence-only material; facet:lifecycle=runtime; facet:surface=docs,policy

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`

- Interfaces, migrations, or operational risks:

  - The retained design-prep worktree remains read-only.
  - The resolution ledger changes terminal accounting only; it does not alter current planning docs
    or blueprint authority.
