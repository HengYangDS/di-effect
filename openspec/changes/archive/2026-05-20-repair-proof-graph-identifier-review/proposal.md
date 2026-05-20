# Proposal: Repair Proof Graph Identifier Review

---

## Why

Full policy rejected the changed-scope proof graph packet field `canonical_owner` because the
structured key suffix `_owner` is not reviewed. The packet should name the authority reference
directly instead of introducing a fuzzy owner suffix.

## What Changes

In scope:

- Rename the rule artifact packet key to `canonical_authority_ref`.
- Assert the key in focused proof graph tests.

Out of scope:

- Changing proof graph semantics or backend execution posture.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=repo.policy.changed_scope; reuse=extend; change=changed-scope
  proof graph packets must use reviewed structured authority identifiers that pass semantic
  identifier review; facet:lifecycle=validation; facet:surface=schema

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/proof_graph/packet.py
    ```

  - `tests/unit/di_effect_tooling/repo/runtime/changed_scope/proof_graph/test_packet.py`
  - `openspec/specs/proof-lane-execution/spec.md`
