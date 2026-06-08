# Proposal: Alias And Ref Code Semantic Tightening

---

## Why

Identifier review still found active machine-readable fields and symbols whose names used broad
ownership or stage language. In the data-platform role contract, the previous owner wording actually
named repo-owned IR or contract authority references, not an owner. The stage constant named current
support also described a promoted support state that requires promotion evidence.

Those names make downstream payloads and tests preserve broad owner/current labels instead of the
contract role they actually enforce.

## What Changes

In scope:

- Rename data-platform role record keys from owner wording to authority-reference wording.
- Rename the current-support stage constant to promoted-support wording while preserving the
  serialized `current-support` value.
- Update terminal agent capsule projection and tests to consume the renamed payload key.
- Update the data-platform live spec and archive this OpenSpec cycle.

Out of scope:

- Changing the serialized support-stage value or current-support domain phrase in prose.
- Large schema normalization from string fields to tuple fields.
- Compatibility aliases for retired field names.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=alias-ref-code-semantic-tightening; reuse=extend; change=data-platform
  role records must name semantic authority references rather than broad semantic owners;
  facet:lifecycle=implementation,validation; facet:surface=schema,docs; facet:authority=repo-local

## Impact

- Data-platform role record constructor, payload, terminal capsule projection, and focused tests.
- Data-platform OpenSpec wording for machine-readable mechanism role records.
