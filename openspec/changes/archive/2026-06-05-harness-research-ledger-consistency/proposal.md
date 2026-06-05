# Proposal: harness-research-ledger-consistency

---

## Why

The agent harness status report and doctor are closed, but the root research ledger still describes
the harness map as needing OpenSpec promotion and a future harness doctor. That makes a high-level
research index contradict the claim-bound residue ledger and can re-open the same long-context
confusion that the harness map was created to prevent.

---

## What Changes

In scope:

- Update the root studies ledger so the agent harness row points at the current closed projection
  and doctor posture.
- Extend the agent harness doctor to reject known stale future-work phrases in the root studies
  ledger when the corresponding residue is accepted or closed.
- Keep the check phrase-bound and read-only, matching the existing dossier consistency model.

Out of scope:

- Changing the `Candidate` research lifecycle status.
- Generating the research ledger from the harness map.
- Reclassifying external harness analogues or adding new harness surfaces.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-research-ledger-consistency; reuse=extend;
  change=agent harness doctor rejects known stale research-ledger future-work phrases for settled
  harness residue; facet:surface=docs; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/dossier_consistency.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - `docs/studies/README.md`
  - `docs/studies/dossiers/README.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No public command changes.
  - The check stays deterministic by registering exact stale phrases instead of inferring research
    state from arbitrary prose.
