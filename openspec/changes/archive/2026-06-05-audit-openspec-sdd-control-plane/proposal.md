# Proposal: audit-openspec-sdd-control-plane

---

## Why

OpenSpec already has many local constraints for capability ownership, facet policy, active changes,
archive layout, routing evidence, and profile repair. The next SDD step is to make the control-plane
boundary explicit so future work can audit SSOT, MECE, DRY, and validation coverage without turning
facets, projections, or gate logic into another ownership layer.

---

## What Changes

In scope:

- Add taxonomy requirements that classify OpenSpec SDD control-plane surfaces as mutable truth,
  derived projection, validation gate, or residual review evidence.
- Add validation requirements that keep SDD audit evidence read-only and traceable to owning paths
  or commands.
- Record the first audit ledger in this change design so follow-up implementation slices can
  converge one boundary at a time.

Out of scope:

- Adding a new capability owner.
- Mutating facet axes, capability profiles, or routing-signal payloads.
- Cleaning non-SDD task worktrees or unrelated dirty branches.
- Rewriting archived proposal history.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-sdd-control-plane-boundaries; reuse=extend;
  change=taxonomy governance classifies SDD control-plane surfaces into SSOT, projection, gate, and
  residue roles without creating another owner registry; facet:lifecycle=validation,authoring;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human
- `openspec-validation`: subject=openspec-sdd-control-plane-audit-evidence; reuse=extend;
  change=validation evidence for SDD control-plane audits remains read-only, traceable, and separate
  from owner or policy mutation decisions; facet:lifecycle=validation; facet:surface=cli,schema;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected specs:

  - `openspec/specs/taxonomy-governance/spec.md`
  - `openspec/specs/openspec-validation/spec.md`

- Interfaces, migrations, or operational risks:

  - Spec-only governance change. Follow-up slices may add executable audit commands or generated
    reports, but this change does not introduce a new CLI surface.
