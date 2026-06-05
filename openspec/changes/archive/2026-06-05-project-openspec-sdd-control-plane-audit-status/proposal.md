# Proposal: OpenSpec SDD Control Plane Audit Status

---

## Why

The control-plane audit report now enumerates SDD boundary classes, but each row only reports its
identity and trace. Maintainers still have to infer whether a row is covered, a missing required
surface, or residual review evidence. That weakens the audit as a closeout surface because a machine
consumer cannot separate actionable gaps from accepted idle lifecycle states or residual signals.

## What Changes

- Add row-level coverage status to the OpenSpec SDD control-plane audit payload.
- Summarize covered, gap, and review rows per boundary class and in the top-level summary.
- Render coverage status in the Markdown audit table.
- Keep the command read-only and non-blocking; existing validation gates remain responsible for
  enforcement.

## Non-Goals

- No automatic repair of missing surfaces.
- No new OpenSpec validation gate.
- No central registry for control-plane rows.
- No mutation of archive history, live specs, capability profiles, or dynamic facet policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-status; reuse=extend;
  change=repo-local OpenSpec control-plane audit evidence classifies each row as covered, gap, or
  review evidence while keeping the report read-only and non-blocking; facet:lifecycle=validation,
  runtime; facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload and rendering tests
