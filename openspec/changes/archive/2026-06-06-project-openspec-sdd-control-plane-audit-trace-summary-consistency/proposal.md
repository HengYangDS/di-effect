# Proposal: OpenSpec SDD Control Plane Audit Trace Summary Consistency

---

## Why

The SDD control-plane audit requires each row to be traceable by a repo path or public command. Rows
also carry `trace_kind`, but integrity checks before this change only verified that some trace field
exists. A row can therefore declare a trace kind that does not match its trace evidence, and
consumers must scan every row to understand the path-vs-command trace mix.

## What Changes

- Add a row-derived `trace_summary` object to the audit JSON payload.
- Count trace evidence by `trace_kind`.
- Extend integrity to verify known trace kinds, trace-kind-to-field consistency, and trace summary
  consistency.
- Render a compact trace summary in Markdown.

## Non-Goals

- No mutation or repair of audit rows.
- No new blocking gate.
- No change to boundary class ownership semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-trace-summary-consistency;
  reuse=extend; change=repo-local OpenSpec control-plane audit evidence publishes and verifies
  row-derived trace-kind counts for path and command evidence; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused control-plane audit payload, Markdown, and integrity tests
