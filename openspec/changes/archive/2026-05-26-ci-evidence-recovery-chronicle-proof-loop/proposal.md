# Proposal: CI Evidence Recovery Chronicle Proof Loop

---

## Summary

Close the remaining P0-P7 loop for remote CI scheduler incidents, skill discovery evidence, and
append-only JSONL/Chronicle handling without creating new skills, registries, or datastores.

## Why

The previous batch proved that stale GitLab `created` pipelines can be scheduler-assignment residue:
local GitLab emulator proof showed repository/job-script validity, runner readiness was separately
verified, and cancel/retry recovered the same remote pipelines.

Two mechanism gaps remain:

- remote CI evidence parsing still flows through bounded text reconstruction instead of consuming
  bounded JSONL rows directly;
- a recovered stale-created observation can continue to look like a live skill opportunity even when
  the same retained fact row records successful recovery.

Those gaps increase IO/token cost for long fact streams and can make resolved provider incidents
look like unresolved skill-growth work.

## Reuse Decision

`extend`: reuse the existing remote CI evidence stream, JSONL stdlib helpers, skill opportunity
scanner, skill proof ledger, CI runtime parity skill, and skill portfolio governance. Do not add a
new skill, external JSON API, database projection, or GitLab polling client.

## What Changes

- Parse approved remote CI JSONL evidence through bounded JSONL row helpers instead of rebuilding a
  large prompt-sized text document.
- Treat a stale scheduler observation with successful recovery in the same row as closed for live
  opportunity projection.
- Keep unresolved stale-created incidents actionable by deriving root-cause classification and the
  smallest recovery action from emulator proof, runner posture, and assignment facts.
- Add proof cases for JSONL/Chronicle fact-stream boundaries and closed scheduler recovery.
- Update CI and skill portfolio references so local emulator proof, remote scheduler proof,
  Chronicle/query-bounded storage, and optional JSON acceleration have one consistent contract.

## Out Of Scope

- Replacing JSONL as the append-only fact stream.
- Adding SQLite, DuckDB, or another query projection before repeated query patterns prove the need.
- Adding `orjson` as a required dependency or second parsing API.
- Creating a new CI scheduler skill or a new meta skill.
- Changing hosted CI topology.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-loop; reuse=extend; change=remote CI evidence
  reads bounded JSONL rows, closes successfully recovered stale scheduler observations, and
  preserves actionable source detail only for unresolved incidents; facet:surface=skills
- `proof-lane-execution`: subject=ci-runtime-parity; reuse=extend; change=stale hosted scheduler
  incidents preserve emulator proof, runner proof, recovery action, and remote success as distinct
  proof lanes; facet:surface=cli

## Validation

- Focused JSONL, skill evidence, and skill task projection tests.
- Skill scan/proof gates.
- OpenSpec strict validation and archive/live-spec checks.
- Docs fast checks for changed references and specs.
- Changed-scope policy.
- GitLab local emulator proof for repository/job-script validity.
- Remote GitLab `dev` and `master` CI success after closeout.
