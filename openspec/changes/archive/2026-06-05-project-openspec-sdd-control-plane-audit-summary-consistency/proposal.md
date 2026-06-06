# Proposal: OpenSpec SDD Control Plane Audit Summary Consistency

---

## Why

The SDD control-plane audit publishes row-level residual disposition data and a derived
`residual_summary`. That summary is useful for handoff, but the audit integrity object does not yet
prove that the summary still matches the rows. If a future edit changes the summary builder or
payload assembly, the report could expose two derived truths.

## What Changes

- Extend audit integrity to verify that `residual_summary` matches the residual rows.
- Publish mismatched residual summary fields as review evidence.
- Keep the command read-only and non-blocking when consistency issues are detected.

## Non-Goals

- No new residual summary fields.
- No mutation or automatic repair of residual rows, live specs, archive history, generated
  projections, or validation gates.
- No new blocking gate.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-summary-consistency; reuse=extend;
  change=repo-local OpenSpec control-plane audit integrity verifies that derived residual summary
  counts match row-level residual disposition evidence; facet:lifecycle=validation, runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit integrity tests
