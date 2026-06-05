# Proposal: Pre-push OpenLineage JSON Boundary Fix

---

## Why

The changed-scope policy gate failed in text-boundary usage because the OpenLineage test parsed
captured JSON with `json.loads(...)` directly.

Tests are governed by the same text-boundary rule: JSON boundary text should be parsed through
`tests._json` helpers so fixture and assertion parsing stays on the canonical loader surface.

## What Changes

In scope:

- Replace the direct `json.loads(...)` call with `parse_json_mapping_text`.
- Remove the now-unused `json` import.
- Archive the repair under the existing proof-lane text-boundary contract.

Out of scope:

- Changing OpenLineage event rendering.
- Relaxing text-boundary policy for tests.
- Broad JSON parsing churn outside the reported finding.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=openlineage-test-json-boundary; reuse=extend; change=OpenLineage
  tests parse captured JSON through test JSON helpers; facet:lifecycle=validation;
  facet:surface=cli; facet:authority=repo-local

## Impact

- `tests/unit/di_effect_tooling/tools/lineage/test_emit_openlineage.py`
