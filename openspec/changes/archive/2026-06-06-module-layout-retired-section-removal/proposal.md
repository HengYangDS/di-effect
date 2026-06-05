# Proposal: module-layout-retired-section-removal

## Summary

Stop the module-layout normalizer from absorbing retired proof-section headers and extend
residue-boundary so those headers cannot return as active source structure.

## Problem

The proof-context section normalizer still treated the retired `Compatibility Surface` and
`Direct Delegations` headers as helper-section content. That made old proof-section names disappear
during normalization instead of surfacing as invalid active structure.

The repository no longer contains real files with those headers, so the remaining behavior was a
compatibility absorption path rather than active module-layout authority.

## Scope

- Stop treating retired proof-section headers as helper-section aliases.
- Add focused module-layout coverage proving those headers now report unknown-section diagnostics.
- Extend residue-boundary coverage for the retired proof-section headers.
- Update proof-baseline authority for the new residue marker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=module-layout-retired-proof-section-residue; reuse=extend; change=active
  residue-boundary rejects retired module-layout proof-section headers.

## Non-Goals

- Changing canonical module-layout section names.
- Removing the separate legacy export-stripping behavior.
- Rewriting archived historical records.
