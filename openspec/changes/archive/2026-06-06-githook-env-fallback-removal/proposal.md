# Proposal: githook-env-fallback-removal

## Summary

Remove the retired `.githooks/_hook/repo/env.py` fallback surface and route hook runtime env/text
behavior through the existing canonical package owners.

## Problem

The hook-local env module duplicated canonical repo env-file resolution, process-env merging, and
text-line reading. It also carried local fallback parsers even though tracked hook entrypoints
bootstrap repository import paths before loading hook runtime modules.

Keeping that layer preserves a second authority for env/text behavior and keeps old fallback marker
names alive in policy fixtures.

## Scope

- Delete `.githooks/_hook/repo/env.py`.
- Update hook consumers to import canonical helpers directly.
- Remove the deleted hook env surface from layout tags, changed-test targeting, and text-boundary
  allowlists.
- Add residue-boundary regression coverage for the retired hook-local env fallback markers.
- Update OpenSpec live specs and archive deltas for the runtime-loading and proof-baseline
  contracts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-boundary-loading`: subject=hook-runtime-env-text-helpers; reuse=extend; change=hook
  runtime env/text behavior uses canonical package owners rather than hook-local fallback modules.
- `proof-baseline`: subject=active-residue-proof; reuse=extend; change=residue-boundary rejects
  retired hook-local env fallback paths, imports, and helper markers.

## Non-Goals

- Changing canonical repo env-file precedence.
- Changing Docker-backed hook env-file behavior.
- Rewriting historical archived OpenSpec records that mention older env fallback work.
