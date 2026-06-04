# Proposal: Pre-Push Agent Harness Format Selection

---

## Why

Protected branch publication failed because `docs/_meta/agent_harness_surface_map.json` is a tracked
generated docs metadata artifact but was missing from the format-selection JSON allowlist. The full
format-selection gate correctly rejected the JSON file before remote publication.

## What Changes

- Add `docs/_meta/agent_harness_surface_map.json` to the tracked JSON allowlist.
- Add generator metadata for the new allowlist row.
- Regenerate the format-selection guide JSON allowlist table.

## Non-Goals

- No relocation of the agent harness surface map.
- No broad JSON-prefix allowance for `docs/_meta`.
- No change to format-selection enforcement semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=agent-harness-format-selection-inventory; reuse=extend; change=the
  format-selection inventory treats the agent harness surface map as generated docs metadata and
  projects it through the existing guide generator.
