# Proposal: OpenSpec SDD Control Plane Audit Boundary Residual Contracts

---

## Why

The control-plane audit now exposes row ownership, artifacts, trace kinds, and residual summaries,
but boundary class assignment is still implicit in row labels. Residual rows also validate
disposition and resolution-channel tokens independently, which leaves invalid combinations able to
look structurally valid.

## What Changes

- Add a row-level `boundary_rationale` field to explain why each row belongs to its boundary class.
- Extend integrity to report rows missing boundary rationale.
- Add canonical residual disposition to resolution-channel combinations.
- Extend integrity to report residual rows whose disposition and channel are individually known but
  semantically incompatible.
- Bump the audit payload schema.

## Non-Goals

- No new mutation authority.
- No blocking behavior for the audit command.
- No new OpenSpec lifecycle commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-boundary-residual-contracts;
  reuse=extend; change=repo-local OpenSpec control-plane audit evidence publishes boundary rationale
  and verifies residual disposition/channel combinations; facet:lifecycle=validation, runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected schema:

  - control-plane audit payload schema 10

- Affected tests:

  - focused control-plane audit payload, row contract, Markdown, and integrity tests
