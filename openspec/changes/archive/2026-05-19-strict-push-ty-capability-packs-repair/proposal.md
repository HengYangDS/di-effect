# Proposal: Strict Push Ty Capability Packs Repair

---

## Why

Strict push surfaced a `ty` diagnostic in capability pack contract metadata merging. The contract
already accepts object-valued metadata overlays, but the local metadata accumulator was inferred
from string literals before merging manifest and caller metadata.

This repair keeps the current-LTS capability authoring contract behavior unchanged while making the
metadata merge type-stable under strict push gates.

---

## What Changes

In scope:

- Type the capability pack metadata accumulator as object-valued before overlay merges.
- Add spec coverage that metadata overlays remain object-valued and do not narrow to string-only
  payloads.

Out of scope:

- Provider execution, target backend execution, persistence, scheduler execution, or any new
  compatibility boundary.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=capability-pack-authoring-contract; reuse=repair; change=current LTS
  capability pack metadata overlays must remain object-valued and strict-gate type-checkable;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/capability_packs.py
    ```

  - `openspec/specs/data-platform/spec.md`

- Interfaces, migrations, or operational risks:

  - No JSON field names, runtime behavior, provider execution support, or current-LTS boundaries
    change.
