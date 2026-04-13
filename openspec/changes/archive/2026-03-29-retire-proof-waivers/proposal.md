# Proposal: Retire proof waivers

## Why

The repository still carried proof-governance debt in two forms:

- uncovered quality inventory surfaces that were only hidden by thresholds or allowlists; and
- doc-size filename exemptions that kept oversized guides out of the hard-fail lane.

Those waivers hid real drift and kept proof lanes from reflecting the live repository surface.

______________________________________________________________________

## What Changes

- Converge quality tooling inventory coverage to zero uncovered checks and runs by routing through
  canonical policy plans, tracked justfile entrypoints, and compatibility-wrapper coverage.
- Split oversized guides into same-named companion pages so parent docs keep stable entry anchors
  while detailed content moves out of the hard doc-size lane.
- Regenerate derived quality and documentation artifacts after the waiver retirement.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: primary invariant=proof lanes stay zero-waiver and live; change=retire uncovered quality-inventory exceptions through canonical proof entrypoints.
- `document-lifecycle`: primary invariant=governed docs keep stable entry anchors under lifecycle gates; change=split oversized guides into companion pages and remove filename-based doc-size exemptions.

______________________________________________________________________

## Impact

- [`.config/tooling/repo/doc_size.toml`](../../../../.config/tooling/repo/doc_size.toml)
- [`.config/tooling/repo/lint_gates.toml`](../../../../.config/tooling/repo/lint_gates.toml)
- [`scripts/run/doc_checks_plan.py`](../../../../scripts/run/doc_checks_plan.py)
- [`scripts/generate/generate_quality_tool_inventory.py`](../../../../scripts/generate/generate_quality_tool_inventory.py)
- [`justfile`](../../../../justfile)
- [`docs/guides/usage/**`](../../../../docs/guides/usage)
- [`docs/guides/data-platform/**`](../../../../docs/guides/data-platform)
- [`docs/_meta/registry.toml`](../../../../docs/_meta/registry.toml)
