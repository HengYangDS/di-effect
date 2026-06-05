# Proposal: global-registry-failure-shell-removal

## Summary

Remove retired global mutation/reset failure shells from map-backend and stdlib config registry
modules, and extend residue-boundary so those shells cannot return.

## Problem

The canonical runtime APIs already use explicit selection and explicit registry construction:
`select_map_backend()`, `build_config_loaders()`, and `build_config_sources()`. The modules still
exposed old global mutation/reset function names whose only behavior was to raise `RuntimeError`
saying the global registry had been removed.

Those failure-only functions kept historical API names alive in active packages and tests.

## Scope

- Delete retired map-backend global selection mutation/reset shells.
- Delete retired config-loader and config-source global registry mutation/reset shells.
- Update focused tests to assert the retired names are absent instead of callable failures.
- Extend residue-boundary to reject the retired names and removed-runtime messages.
- Remove the outdated map-backend appendix snippet that still showed the failure shells.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=global-registry-failure-shell-residue; reuse=extend; change=active
  residue-boundary rejects retired global registry failure shell names and messages.

## Non-Goals

- Changing explicit map backend selection behavior.
- Changing config file dispatch semantics.
- Removing historical archive records.
