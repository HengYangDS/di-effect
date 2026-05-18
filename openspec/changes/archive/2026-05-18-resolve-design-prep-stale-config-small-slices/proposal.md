# Proposal: resolve-design-prep-stale-config-small-slices

---

## Why

The design-prep config-policy queue still contains a few small paths whose evidence is already
decisive. Two retained `agents/team` paths were moved into the canonical
`.config/tooling/control_plane/team/` surface, while the retained IDE and lint README variants point
back to retired `scripts.*` or `just` entrypoints.

Closing only these narrow paths reduces queue noise without making a broad judgment about the
remaining config policy TOML files.

---

## What Changes

In scope:

- Mark retained `.config/tooling/agents/team/README.md` as absorbed by the canonical
  `.config/tooling/control_plane/team/README.md`.
- Mark retained `.config/tooling/agents/team/role-matrix.template.json` as absorbed by the canonical
  `.config/tooling/control_plane/team/role-matrix.template.json`.
- Reject retained `.config/ide/README.md`, `.config/lint/README.md`, and
  `.config/lint/prose/README.md` as stale command/path guidance.
- Record the config small-slice pack in the terminal absorption note.

Out of scope:

- Changing current config policy files.
- Resolving broad `.config/tooling/repo/*.toml` policy surfaces.
- Deleting the retained design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-stale-config-small-slices; reuse=extend;
  change=tracked design-prep resolution decisions close absorbed or stale config-policy paths;
  facet:lifecycle=runtime; facet:surface=config,policy

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/planning/design-prep/terminal-absorption.md`

- Interfaces, migrations, or operational risks:

  - Decisions only affect design-prep terminal accounting.
  - The retained design-prep worktree remains read-only.
