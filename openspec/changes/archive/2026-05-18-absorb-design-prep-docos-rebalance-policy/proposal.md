# Proposal: absorb-design-prep-docos-rebalance-policy

---

## Why

The remaining config-policy queue includes a useful design-prep update for DocOS rebalance policy:
directory-depth, flat-file, flat-subdirectory thresholds, plus `_generated/**` exclusion. Unlike the
stale command-policy config variants, this is current-LTS actionable and improves authored-doc
structure reporting.

---

## What Changes

In scope:

- Add `max_directory_depth`, `max_flat_files`, and `max_flat_subdirs` options to the package-owned
  `di-effect docs rebalance` command.
- Apply `exclude_glob` before building directory profiles so generated documentation does not affect
  directory-shape findings.
- Update `.config/tooling/docs/rebalance.toml` with the retained thresholds and `_generated/**`
  exclusion.
- Add tests for directory-shape findings and generated-doc exclusion.
- Mark the retained rebalance config path as absorbed in the design-prep resolution ledger.

Out of scope:

- Changing DocOS rollout orchestration.
- Absorbing unrelated config-policy entries.
- Mutating or deleting the retained design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-rebalance-policy; reuse=extend; change=DocOS rebalance detects
  directory-shape issues through tracked policy thresholds; facet:lifecycle=runtime;
  facet:surface=docs,config,tests

---

## Impact

- Affected code/config/tests:

  - `.config/tooling/docs/rebalance.toml`
  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/structure/rebalance.py`
  - `tests/unit/di_effect_tooling/docs/structure/test_rebalance.py`

- Interfaces, migrations, or operational risks:

  - Existing rebalance findings remain.
  - Reports include three additional summary counters.
  - New options default to the tracked policy values.
