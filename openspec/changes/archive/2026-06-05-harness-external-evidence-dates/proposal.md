# Proposal: harness-external-evidence-dates

---

## Why

The agent harness surface map records external reference models as evidence, but those rows do not
carry a machine-readable observation date. The dossier lists dated evidence, yet the JSON map loses
that fact, which weakens the repository's ability to tell whether new harness conclusions rest on
dated observation or remembered upstream behavior.

---

## What Changes

In scope:

- Add `observed_date` to each external reference model in the harness surface map.
- Extend the agent harness doctor to require ISO `YYYY-MM-DD` observed dates on external reference
  rows.
- Align the agent harness dossier evidence inventory with the refreshed observation date.

Out of scope:

- Treating external references as repository authority.
- Fetching remote URLs during local governance checks.
- Changing the harness surface family taxonomy or residue status.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-external-evidence-dates; reuse=extend;
  change=agent harness external reference evidence rows carry machine-readable observed dates;
  facet:surface=docs; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing JSON consumers that ignore unknown fields continue to work.
  - The governance check remains offline and only validates local map structure.
