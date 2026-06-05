# Proposal: agent-harness-status-typed-projection

---

## Why

Full `ty` validation rejects the agent harness residue projection helper because the local
`projected` mapping is inferred from its initial string and tuple values before optional fields are
added. The public helper contract already returns `dict[str, object]`; the implementation should
make that dynamic projection boundary explicit.

---

## What Changes

In scope:

- Annotate the residue projection mapping as `dict[str, object]` before optional fields are added.
- Keep the emitted status report payload unchanged.

Out of scope:

- Changing the agent harness status schema.
- Changing residue row field names or values.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-status-typed-projection; reuse=extend;
  change=agent harness status residue projections keep their dynamic mapping type explicit while
  preserving emitted payload shape; facet:surface=cli; facet:consumer=hybrid

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

- Validation:

  - `di-effect repo check quality ty`
  - focused agent harness status report tests
