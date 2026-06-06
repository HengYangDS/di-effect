# Proposal: Harness Map Schema Version Contract

---

## Why

The agent harness surface map gained new machine-readable fields for feedback loops and deferred
maintenance trigger refs, but the map-level `schema_version` still remained on the prior contract
version. That makes a shape-changing harness update look like ordinary content drift to downstream
agents and status-report consumers.

The map schema needs the same explicit version discipline already used by the derived status report:
when machine consumers must understand a new field contract, the checked map version must advance
and the status report must project the source map version it consumed.

## What Changes

- Advance the agent harness surface map schema to v3.
- Require the map doctor to reject stale v2 maps.
- Project `map_schema_version` from the source map into the read-only harness status report.
- Advance the status report schema to v12 because the JSON payload gains a new top-level field.
- Render the map schema version in the human-readable harness status summary.

## Non-Goals

- No generation of the harness surface map from multiple sources.
- No change to residue semantics or review-trigger routing.
- No runtime state mutation or remote publication.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-map-schema-version-contract; reuse=extend; change=the
  agent harness map schema advances to v3 and derived status reports expose the consumed map schema
  version; facet:surface=agent-harness-map,status-report; facet:lifecycle=validation,reporting;
  facet:authority=repo-local
