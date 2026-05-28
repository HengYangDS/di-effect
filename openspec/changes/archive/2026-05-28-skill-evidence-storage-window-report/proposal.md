# Proposal: Skill Evidence Storage Window Report

## Why

The skill opportunity report already records `tail_sample_rows=200` in its JSON storage audit, but
the Markdown report only shows the tail byte limit. That leaves the agent-facing report weaker than
the machine payload: a maintainer can see that `var/system/chronicle.jsonl` is large and bounded by
bytes, but cannot see from the report that the audit is also row-bounded.

This matters for skill discovery because the current evidence says large JSONL streams are not a
storage migration trigger by themselves. The report should make the dual row-and-byte window visible
before anyone proposes a new datastore or parser dependency.

## What Changes

- Render the storage audit tail row limit in `opportunities.md`.
- Keep the existing JSON payload shape, bounded JSONL readers, and known-stream classifications.
- Add focused test coverage and an OpenSpec scenario for the agent-facing report projection.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-storage-audit; reuse=extend; change=agent-facing
  storage audit report must expose both tail row and byte limits; facet:surface=skills;
  facet:lifecycle=validation

## Non-Goals

- No JSONL migration, compaction, SQLite, Parquet, or new evidence store.
- No `orjson` dependency or parser API change.
- No new skill, proof ledger split, or activation contract owner.

## Impact

- `skill-scan` Markdown output now shows the row limit that was already present in the JSON audit.
- Large known streams such as Chronicle remain classified by bounded reader strategy rather than
  becoming live opportunities solely due to size.
