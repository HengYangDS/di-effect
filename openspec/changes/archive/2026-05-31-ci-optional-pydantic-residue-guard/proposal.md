# Proposal: ci-optional-pydantic-residue-guard

## Summary

Close the active CI guidance gap that allowed `.config/ci/README.md` to describe optional Pydantic
proof lanes as `Pydantic optional-family split` even though the Python 3.12 epoch has one Pydantic
optional runtime family.

## Problem

The residue-boundary proof already rejects pre-floor Python, runtime-floor, and version-suffixed
optional Pydantic support claims on packages, tools, examples, skills, githooks, and selected docs.
It does not scan `.config/ci/`, so active CI guidance can still reintroduce retired optional
Pydantic optional-family split identity language without failing at commit or pre-push.

## Scope

- Extend active epoch residue scanning to `.config/ci/`.
- Add regression coverage that `.config/ci/README.md`-style version-suffixed optional Pydantic
  references are in scope.
- Replace the stale optional Pydantic optional-family split identity wording with the current
  Pydantic optional proof family.
- Compact same-gate residue surfaced by the full-scope proof when it is in the touched proof
  boundary.
- Update the live proof-baseline spec so the expected blocking behavior is explicit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=active-epoch-residue-proof; reuse=extend; change=active epoch residue
  full-scope proof covers active CI guidance.
- `agent-surface-contracts`: subject=skill-proof-summary-surface; reuse=extend; change=skill proof
  summaries use authority terminology for primary conflict metrics while preserving stable machine
  summary keys.

## Non-Goals

- Changing optional dependency policy or lock generation.
- Reintroducing `optional-pydantic-versioned` or `optional-pydantic-versioned` surfaces.
- Broad CI layout refactoring.
