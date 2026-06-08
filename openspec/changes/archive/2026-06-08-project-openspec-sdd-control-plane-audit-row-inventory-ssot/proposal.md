# Proposal: OpenSpec SDD Control Plane Audit Row Inventory SSOT

---

## Why

The control-plane audit report builder still owns both payload assembly and the row inventory that
defines OpenSpec SDD evidence. That keeps the renderer and the inventory source coupled, and it
makes subsequent owner summaries, artifact summaries, and row contracts harder to add without
expanding the report module.

## What Changes

- Move the canonical control-plane audit row inventory into a dedicated inventory module.
- Keep report assembly and Markdown rendering in the report module.
- Preserve the audit payload schema and row content.
- Add focused regression coverage proving inventory extraction does not change row evidence.

## Non-Goals

- No payload schema change.
- No new audit rows.
- No mutation behavior or blocking gate.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-row-inventory-ssot; reuse=extend;
  change=repo-local OpenSpec control-plane audit rows are owned by a canonical inventory module
  instead of the report renderer; facet:lifecycle=validation,runtime; facet:surface=cli,schema;
  facet:execution=host; facet:consumer=agent,human; facet:authority=repo-local

## Impact

- Affected command:

  - `di-effect repo openspec control-plane-audit`

- Affected code:

  - control-plane audit report and inventory modules

- Affected tests:

  - focused control-plane audit tests
