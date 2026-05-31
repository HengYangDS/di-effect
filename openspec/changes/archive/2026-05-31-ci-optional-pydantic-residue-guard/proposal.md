# Proposal: ci-optional-pydantic-residue-guard

## Summary

Close the active CI guidance gap that allowed `.config/ci/README.md` to describe optional Pydantic
proof lanes as `pydantic v1 vs v2` even though the Python 3.12 epoch has one Pydantic 2 optional
runtime family.

## Problem

The residue-boundary proof already rejects retired Python 3.6, py36, and Pydantic 1 support claims
on packages, tools, examples, skills, githooks, and selected docs. It does not scan `.config/ci/`,
so active CI guidance can still reintroduce retired optional Pydantic split-lane language without
failing at commit or pre-push.

## Scope

- Extend active epoch residue scanning to `.config/ci/`.
- Add regression coverage that `.config/ci/README.md`-style Pydantic 1 references are in scope.
- Replace the stale optional Pydantic split-lane wording with the current Pydantic 2 optional proof
  family.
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
- Reintroducing `optional-pydantic1` or `optional-pydantic2` surfaces.
- Broad CI layout refactoring.
