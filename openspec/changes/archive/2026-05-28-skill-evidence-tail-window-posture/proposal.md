# Proposal: Skill Evidence Tail Window Posture

## Why

The skill opportunity storage audit now exposes the configured JSONL row and byte limits, but large
known bounded streams still hide which limit is actually shaping the retained tail window. On the
current local evidence set, `var/system/chronicle.jsonl` samples fewer than 200 complete rows
because the 200 KB byte cap is reached first, and `var/reports/quality/policy-step-timings.jsonl`
shows the same posture.

That matters for skill discovery: a clean opportunity report should be able to show whether recent
evidence visibility is row-limited or byte-limited without turning known JSONL streams into prompt
documents, exact metric churn, or a premature datastore migration.

## What Changes

- Add a stable `tail_sample_window` enum for large known bounded JSONL streams and projection
  candidates.
- Render that posture in the existing storage audit table without exposing volatile exact counters
  for known bounded streams.
- Add focused unit coverage and an OpenSpec scenario for the storage audit boundary.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-storage-audit; reuse=extend; change=large-stream
  audit rows expose stable effective JSONL tail-window posture while preserving exact counters only
  for projection candidates; facet:surface=skills; facet:lifecycle=validation

## Non-Goals

- No new skill, proof ledger split, routing registry, or activation contract owner.
- No JSONL migration, SQLite, Parquet, DuckDB, compaction job, or datastore projection.
- No `orjson` dependency or parser API change.
- No full-history scan of Chronicle or other append-only evidence streams.

## Impact

- Agents can tell whether a large bounded evidence stream is row-limited, byte-limited, or complete
  within the configured audit window.
- Known bounded streams remain summarized by stable decision posture rather than exact row or byte
  counters.
