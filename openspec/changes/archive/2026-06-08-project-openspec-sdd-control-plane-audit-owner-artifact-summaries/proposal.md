# Proposal: OpenSpec SDD Control Plane Audit Owner And Artifact Summaries

---

## Why

The audit payload exposes boundary, trace, and residual summaries, but consumers still need to scan
all rows to answer two common control-plane questions: which owner capabilities carry the audit
surface, and which generated or related artifact paths are represented. Those are summary concerns,
not renderer concerns.

## What Changes

- Add a row-derived `owner_summary` object to the audit JSON payload.
- Add a row-derived `artifact_summary` object to the audit JSON payload.
- Render compact owner and artifact summaries in Markdown.
- Extend integrity to verify both summaries against row evidence.
- Bump the audit payload schema.

## Non-Goals

- No new audit rows.
- No mutation or regeneration behavior.
- No new blocking gate.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-owner-artifact-summaries;
  reuse=extend; change=repo-local OpenSpec control-plane audit evidence publishes and verifies
  owner-capability and artifact-path summaries derived from audit rows; facet:lifecycle=validation,
  runtime; facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload, Markdown, and integrity tests
