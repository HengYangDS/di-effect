# Tasks: Stabilize quality inventory runtime

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the hotfix scope is limited to the broken quality inventory runtime chain.
- [x] 0.2 Route the normative delta to `runtime-boundary-loading` instead of reopening the broader
  hosted-CI change.
- [x] 0.3 Record the package-layer ownership and local-bootstrap decisions in `design.md`.

______________________________________________________________________

## Implementation

- [x] 1.1 Restore the missing tracked `di_effect_tooling.repo.quality_tool_inventory_*` helper
  modules required by the generator and compatibility wrappers.
- [x] 1.2 Patch the affected quality inventory entrypoints to bootstrap checkout-local repo/package
  paths before importing the new helper modules.
- [x] 1.3 Extend the affected entrypoints to tolerate host processes that already loaded an older
  installed `di_effect_tooling` package.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted Ruff checks for the repaired scripts and package-layer helper modules.
- [x] 2.2 Run targeted pytest coverage plus direct `generate_quality_tool_inventory` help, check,
  and generation commands.
- [x] 2.3 Archive the change after the hotfix lands and live specs are synchronized.
