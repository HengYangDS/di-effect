# Proposal: OpenSpec SDD Control Plane Audit Summary Surface Consistency

---

## Why

The SDD control-plane audit already derives top-level summary counts, boundary-class summary counts,
and residual summary counts from the same row inventory. Residual summary consistency is verified,
but the other summary surfaces can still drift if future report assembly code changes one projection
path without updating the others. That leaves multiple derived count surfaces without a single
verification point.

## What Changes

- Centralize audit status and top-level summary derivation in the summary helper module.
- Extend audit integrity to verify top-level and boundary-class summary surfaces against row
  evidence.
- Publish mismatched summary fields as read-only review evidence.
- Keep the audit command read-only and non-blocking when summary drift is detected.

## Non-Goals

- No new mutation or repair behavior.
- No new blocking gate.
- No changes to boundary-class ownership semantics or residual disposition tokens.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-summary-surface-consistency;
  reuse=extend; change=repo-local OpenSpec control-plane audit integrity verifies top-level and
  boundary-class summary surfaces against row-level evidence; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload and integrity tests
