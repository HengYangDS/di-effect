# Proposal: OpenSpec SDD Control Plane Audit Integrity

---

## Why

The SDD control-plane audit now reports boundary classes and row coverage status. It still assumes
the audit inventory itself is well-formed. If a future edit duplicates a row id, assigns a row to an
unknown boundary class, omits trace identity, or drops coverage status, the report can look complete
while its own evidence model is no longer MECE or traceable.

## What Changes

- Add an `integrity` object to the control-plane audit JSON payload.
- Detect duplicate row ids, missing row ids, unknown boundary classes, missing trace identity,
  missing coverage status, and rows that do not explicitly disallow audit mutation.
- Render a Markdown integrity section for human review.
- Keep integrity findings read-only; validation gates and explicit OpenSpec changes remain the
  mutation path.

## Non-Goals

- No automatic repair of audit inventory rows.
- No new blocking gate.
- No central registry for control-plane audit rows.
- No mutation of live specs, profiles, dynamic facet policy, active changes, or archive history.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-integrity; reuse=extend;
  change=repo-local OpenSpec control-plane audit evidence publishes read-only integrity checks for
  MECE row identity, boundary classes, trace identity, coverage status, and mutation policy;
  facet:lifecycle=validation,runtime; facet:surface=cli,schema; facet:execution=host;
  facet:consumer=agent,human; facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload and rendering tests
