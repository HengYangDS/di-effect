# Proposal: resolve-design-prep-docs-metadata-stable-path

---

## Why

The remaining design-prep docs metadata bucket includes `docs/_meta/stable_paths.toml`. Comparing
the retained quarry version with current `dev` shows that the quarry variant removes the hard stable
paths for `rules/agents/directives/active.md` and
`docs/_meta/agent_directives/command_plane_convergence.json`.

Those paths are active canonical surfaces in `AGENTS.md` and `rules/agents/directives/active.md`.
Absorbing the quarry version would regress agent startup and directive projection truth, so this
exact path should close as rejected evidence.

---

## What Changes

In scope:

- Add a rejected exact-path resolution for `docs/_meta/stable_paths.toml`.
- Record why only this docs metadata path is closed in the terminal absorption note.
- Verify design-prep terminal and triage accounting after the decision.

Out of scope:

- Resolving `docs/_meta/collections.toml`.
- Resolving `docs/_meta/redirects.toml`.
- Changing DocOS metadata generation behavior.
- Deleting the retained design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-docs-metadata-stable-path-resolution;
  reuse=extend; change=tracked design-prep resolution decisions close a directive-regressing
  stable-path metadata variant; facet:lifecycle=runtime; facet:surface=docs,policy

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`

- Interfaces, migrations, or operational risks:

  - The retained design-prep worktree remains read-only.
  - The decision affects terminal accounting only and does not mutate DocOS metadata.
