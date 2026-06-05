# Proposal: docos-registry-legacy-key-removal

## Summary

Remove DocOS registry `docs`/`entries` input-key compatibility and extend residue-boundary so the
legacy registry key path cannot return to active source.

## Problem

The tracked DocOS machine registry uses `[[documents]]`, and the registry renderer emits only the
canonical `documents` payload. The shared registry reader still accepted old `docs` and `entries`
payload keys, and tests still proved that compatibility path.

Those branches kept historical registry input names alive in active package and test surfaces.

## Scope

- Make DocOS registry readers consume only the canonical `documents` key.
- Update catalog, control-plane, and orphan-governance tests to use or assert canonical registry
  behavior.
- Extend residue-boundary to reject the removed DocOS registry legacy-key markers.
- Update proof-baseline coverage for the removed legacy-key marker family.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=docos-registry-legacy-key-residue; reuse=extend; change=active
  residue-boundary rejects retired DocOS registry legacy-key markers.

## Non-Goals

- Changing generated `docs/_meta/catalog.json` output shape.
- Changing DocOS registry synchronization or rendering semantics.
- Removing historical archive records.
