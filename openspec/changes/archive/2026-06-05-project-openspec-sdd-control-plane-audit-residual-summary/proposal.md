# Proposal: OpenSpec SDD Control Plane Audit Residual Summary

---

## Why

The SDD control-plane audit now publishes residual disposition metadata on each review row. Machine
consumers still have to scan every row to answer a basic closeout question: how many residuals are
retained archive evidence, routing-review evidence, projection regeneration work, or lifecycle
closeout residue. That weakens the audit as a compact handoff surface.

## What Changes

- Add a top-level `residual_summary` object to the control-plane audit JSON payload.
- Count residual review rows by disposition and resolution channel.
- Render a compact residual summary section in Markdown before the boundary-class row tables.
- Keep residual summary as read-only evidence; row-level disposition remains the source data.

## Non-Goals

- No new residual disposition tokens.
- No mutation of residual rows, live specs, archive history, generated projections, or validation
  gates.
- No blocking gate for residual counts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-residual-summary; reuse=extend;
  change=repo-local OpenSpec control-plane audit evidence publishes a read-only residual disposition
  summary for machine and human handoff; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload and Markdown rendering tests
