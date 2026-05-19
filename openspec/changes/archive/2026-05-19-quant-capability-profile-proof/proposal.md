# Proposal: Quant Capability Profile Proof

---

## Why

The capability pack authoring contract now exposes quant/data-platform authoring and lowering refs.
The repo needs a tracked proof that the quant data-platform scenario reaches local apply, workcell,
and evidence closure without treating target backends as current support.

---

## What Changes

In scope:

- Add a focused test for quant-data-platform profile -> data-pipeline pack -> local apply ->
  workcell/evidence closure.
- Assert provider execution, mutation, and target engine execution remain unsupported.

Out of scope:

- Target backend execution, provider persistence, mutation, or model registry support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=quant-capability-profile-proof; reuse=extend; change=quant data-platform
  profile proof must exercise current-LTS local workcell/evidence closure without target backend
  execution; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`
  - `openspec/specs/data-platform/spec.md`

- Interfaces, migrations, or operational risks:

  - Test-only proof; no public runtime behavior changes.
