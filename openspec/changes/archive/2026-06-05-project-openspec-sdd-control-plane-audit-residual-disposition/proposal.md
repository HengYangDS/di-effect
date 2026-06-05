# Proposal: OpenSpec SDD Control Plane Audit Residual Disposition

---

## Why

The SDD control-plane audit separates covered, gap, and review rows and proves payload shape with
integrity checks. The remaining residual review rows still carry a generic `residual_signal`
classification, so future maintainers must infer whether a residual should be retained as archive
evidence, reviewed through routing signals, fixed by regenerating a projection, or cleared by
lifecycle closeout.

## What Changes

- Add machine-readable residual disposition metadata to control-plane audit residual rows.
- Render residual disposition in the Markdown audit table.
- Extend audit integrity checks so residual review rows must publish known disposition and
  resolution-channel metadata.
- Keep residual disposition read-only; accepted remediation still requires the explicit OpenSpec
  change lifecycle or the owning validation/projection command.

## Non-Goals

- No automatic rewrite of archived proposal history.
- No automatic repair of live capability specs, profiles, or facet policy.
- No new blocking gate.
- No second residual registry outside the audit evidence model.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-residual-disposition;
  reuse=extend; change=repo-local OpenSpec control-plane audit evidence publishes bounded residual
  disposition and integrity checks for residual review rows; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local
- `taxonomy-governance`: subject=openspec-sdd-control-plane-residual-disposition-boundaries;
  reuse=extend; change=SDD control-plane residual review evidence distinguishes retained archive
  evidence, routing review, projection regeneration, and lifecycle closeout without mutating
  taxonomy truth directly; facet:lifecycle=validation; facet:surface=schema;
  facet:consumer=agent,human; facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload, integrity, and rendering tests
