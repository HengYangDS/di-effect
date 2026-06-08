# Proposal: retired-terms-target-cleanup-20260608

## Why

The retired-term policy active-scope target list still referenced a planning document path that has
already moved to the planning archive. That left the gate blocked by a missing file instead of
scanning only current active target surfaces.

---

## What Changes

- Remove the stale planning target from `.config/tooling/repo/meta/vocabulary.toml`.
- Add unit coverage that the tracked retired-term target list resolves to existing files.
- Extend repo-ontology governance so active-scope vocabulary targets must resolve to tracked active
  files.
- Normalize legacy archived OpenSpec task status headers exposed by the archive-layout gate.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=retired-terms-target-cleanup-20260608; reuse=extend;
  change=active-scope vocabulary target lists resolve only to tracked active files and do not keep
  stale archive-era paths; facet:lifecycle=validation; facet:surface=config,tests;
  facet:authority=repo-local

---

## Non-Goals

- Changing retired-term pattern semantics.
- Scanning archived planning files as active target surfaces.
- Changing completed archive task semantics beyond status-layout normalization.
