# Proposal: resolve-design-prep-stale-small-slices

---

## Why

The design-prep resolution ledger is now the bounded way to close retained quarry paths without
copying stale files into `dev`. The remaining small slices include several obvious regressions:
tooling docs that point back to retired direct module/script entrypoints, a root `conftest.py`
variant that bypasses the current bootstrap helper, and an old generated compliance report.

Closing those entries first shrinks the active queue and keeps follow-up absorption focused on
material that may still need real implementation.

---

## What Changes

In scope:

- Add rejected resolution decisions for stale small design-prep paths under `tools/`, `conftest.py`,
  and `var/reports`.
- Update the terminal absorption planning note with the stale-small-slice pack outcome.
- Verify that terminal and slice reports apply the new decisions.

Out of scope:

- Changing tool-stack, MCP, autonomy, pytest, or compliance runtime behavior.
- Deleting the retained design-prep worktree.
- Resolving broad `docs`, `packages`, `scripts`, or `tests` slices.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-stale-small-slice-resolution; reuse=extend;
  change=tracked design-prep resolution decisions close stale small terminal slices;
  facet:lifecycle=runtime; facet:surface=docs,schema

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`

- Operational risks:

  - Decisions only affect terminal/slice accounting.
  - The retained design-prep worktree remains unchanged.
