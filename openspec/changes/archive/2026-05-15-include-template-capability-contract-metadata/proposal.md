# Proposal: include-template-capability-contract-metadata

---

## Why

Capability profile checks now use capability pack contracts, but generated profile templates still
only include pack and scenario metadata. A human or agent reading the generated profile should see
the selected contract id and required field boundary without consulting the catalog first.

---

## What Changes

In scope:

- Add compact capability contract metadata to generated capability transition profiles.
- Show the capability contract id in profile-template summary output.
- Keep governance templates unchanged except for a `contract: -` summary line.

Out of scope:

- Changing profile template required fields.
- Executing profiles, proofs, providers, filesystem adapters, or mutations.
- Adding target backend support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=capability-profile-template-contract-metadata; reuse=extend;
  change=Generated capability profile templates carry compact contract metadata so users and agents
  can see the selected authoring/runtime boundary in the profile itself;
  facet:lifecycle=authoring,validation; facet:surface=cli,schema
- `agent-surface-contracts`: subject=template-contract-continuation-ref; reuse=extend;
  change=Profile-template summaries expose the selected capability contract id as a bounded
  continuation ref; facet:lifecycle=authoring; facet:surface=cli

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.transition_packs.templates`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_templates.py`

- Interfaces, migrations, or operational risks:

  - Additive metadata fields only.
  - No runtime behavior changes.
  - Existing profile templates remain valid.
