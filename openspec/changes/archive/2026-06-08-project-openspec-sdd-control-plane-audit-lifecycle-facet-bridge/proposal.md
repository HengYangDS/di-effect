# Proposal: OpenSpec SDD Control Plane Audit Lifecycle Facet Bridge

---

## Why

OpenSpec proposals describe lifecycle, surface, execution, consumer, and authority facets, but the
control-plane audit rows did not expose which lifecycle stage or facet dimensions each row covers.
That made facet coverage review depend on scanning prose instead of row-derived evidence.

## What Changes

- Add row-level lifecycle/facet bridge metadata:

  - `lifecycle_stage`
  - `facet_dimensions`

- Add a row-derived `bridge_summary` payload section.
- Render the lifecycle/facet bridge summary in Markdown.
- Extend integrity to verify bridge metadata presence, known tokens, and summary consistency.
- Bump the audit payload schema.

## Non-Goals

- No new facet vocabulary authority.
- No new mutation or regeneration command.
- No blocking behavior for the audit command.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-lifecycle-facet-bridge;
  reuse=extend; change=repo-local OpenSpec control-plane audit evidence publishes and verifies
  lifecycle/facet bridge metadata derived from audit rows; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected schema:

  - control-plane audit payload schema 11

- Affected tests:

  - focused control-plane audit payload, Markdown, and integrity tests
