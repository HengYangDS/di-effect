# Proposal: doc-redirect-mapping-alias-removal

## Summary

Remove the retired doc redirect mapping source alias from active governance code and extend
residue-boundary so that alias cannot return.

## Problem

The redirect-mapping duplication check imported the canonical `DocRedirectMappingSource` class but
also rebound it as `CompatibilityMappingSource`. Focused tests constructed source rows through that
alias, keeping an old compatibility API name alive in active package and test surfaces.

The alias did not provide behavior; it only preserved historical naming around explicit mapping
compatibility validation.

## Scope

- Delete the active `CompatibilityMappingSource` alias from redirect-mapping duplication runtime.
- Type redirect-mapping duplication helpers directly with `DocRedirectMappingSource`.
- Update focused tests to construct mapping source rows through the canonical class.
- Extend residue-boundary coverage for the retired alias name in active source.
- Update proof-baseline authority for the new residue marker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=doc-redirect-mapping-source-alias-residue; reuse=extend; change=active
  residue-boundary rejects the retired doc redirect mapping source alias name.

## Non-Goals

- Changing redirect TOML parsing or target resolution behavior.
- Changing the canonical `DocRedirectMappingSource` registration policy.
- Rewriting archived historical records.
