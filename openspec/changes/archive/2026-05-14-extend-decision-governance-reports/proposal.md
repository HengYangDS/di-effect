# Extend Decision Governance Reports

## Why

The ADR/DEC correctness closeout made the current record set coherent. The remaining risk is
regression over time: code, specs, and command surfaces can move after a decision is accepted, and a
reviewer needs a small set of command surfaces that expose those risks without reading the entire
graph by hand.

## What Changes

Add the post-closeout ADR/DEC hardening surfaces that keep decision records from silently aging
after the closeout batch: staleness reporting, changed-target drift radar, richer graph trace
lenses, dry-run preflight guidance, high-authority spot checks, stronger authority-overlap
detection, and a local closeout evidence bundle.

- Extend `di-effect docs decision trace` with command, OpenSpec capability, and grouped lens
  reporting.
- Add read-only staleness, drift, and spot-check reports under `di-effect docs decision`.
- Add a local evidence-bundle writer for closeout review.
- Add dry-run authoring preflight guidance for generated artifacts and impact/evidence review.
- Strengthen `decision-boundary` authority-overlap detection while preserving legitimate mixed
  process/tooling terminology.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-governance-post-closeout-reports; reuse=extend;
  change=ADR/DEC decision-record lifecycle tooling exposes staleness, drift, richer trace,
  spot-check, dry-run preflight, authority-overlap, and local evidence-bundle review surfaces;
  facet:lifecycle=authoring,validation; facet:surface=cli,docs

## Non-Goals

- Do not change ADR/DEC primary-record authority by report generation.
- Do not publish remote branches or make evidence bundles tracked generated artifacts.
- Do not replace OpenSpec behavior specs with decision-record reports.
