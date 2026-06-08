# Proposal: OpenSpec SDD Control Plane Audit Row Contract Builders

---

## Why

The audit row inventory is now isolated from report rendering, but row dictionaries are still
assembled by ad hoc helper functions inside the inventory module. That leaves the row schema
contract implicit and makes subsequent integrity checks depend on duplicated knowledge of required
fields.

## What Changes

- Add a dedicated row contract module for audit row construction helpers and required row-field
  constants.
- Route inventory row construction through those contract helpers.
- Preserve the audit payload schema and emitted row content.
- Add focused regression coverage for the contract helpers and inventory output.

## Non-Goals

- No payload schema change.
- No new audit rows.
- No new blocking gate.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-row-contract-builders;
  reuse=extend; change=repo-local OpenSpec control-plane audit inventory uses canonical row contract
  builders for required row fields; facet:lifecycle=validation,runtime; facet:surface=cli,schema;
  facet:execution=host; facet:consumer=agent,human; facet:authority=repo-local

## Impact

- Affected code:

  - control-plane audit inventory and row contract modules

- Affected tests:

  - focused control-plane audit tests
