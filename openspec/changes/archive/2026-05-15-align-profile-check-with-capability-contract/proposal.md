# Proposal: align-profile-check-with-capability-contract

---

## Why

Capability pack contracts now state which profile fields are required and which are optional. The
profile explanation and check flow still applies older generic warnings for missing root refs,
proof ids, and command refs. That makes minimal capability profiles look unhealthy even when the
selected pack contract allows those fields to remain optional.

---

## What Changes

In scope:

- Make shared capability profile diagnostics use the selected capability pack contract.
- Treat contract-required fields as the readiness boundary for capability profiles.
- Expose a compact capability contract ref in profile explanation and profile-check JSON.
- Keep governance and external-governance diagnostics unchanged.

Out of scope:

- Executing proofs, providers, filesystem adapters, or mutations.
- Changing profile template defaults or transition run behavior.
- Treating target backends as current support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=capability-profile-contract-diagnostics; reuse=extend;
  change=Capability profile checks use current-LTS capability pack contracts to distinguish
  required authoring fields from optional proof, command, and evidence fields;
  facet:lifecycle=authoring,validation; facet:surface=cli,schema
- `agent-surface-contracts`: subject=profile-check-contract-ref; reuse=extend;
  change=Profile-check JSON carries a bounded capability contract ref so agents can continue from
  the authoring boundary without loading the full catalog; facet:lifecycle=validation;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.transition_packs.explain`
  - `di_effect_tooling.repo.transition_packs.profile_flow.check_cli`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_explain.py`

- Interfaces, migrations, or operational risks:

  - Additive JSON fields only.
  - Capability profile warnings become less noisy when a selected contract marks proof, command,
    evidence, and root refs optional.
  - Missing contract-required fields still return warning status.
