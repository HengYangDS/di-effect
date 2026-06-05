# Proposal: agent-harness-dossier-consistency

---

## Why

The harness map now reports `closed`, but the research dossier can still carry stale prose from an
earlier slice. One current example is the conversation ledger saying the generated harness status
report "remains future work" after the map marks that residue closed.

That weakens the closeout signal: the machine map is correct, but the human-facing analysis surface
can still tell a different story.

---

## What Changes

In scope:

- Extend the read-only agent harness doctor to reject known stale dossier phrases when their mapped
  residue is already closed.
- Fix the current stale generated-status sentence in the harness dossier.
- Add focused regression coverage.

Out of scope:

- General natural-language inference over all dossier prose.
- Removing valid open questions that are not tied to closed residue.
- Adding a new public command.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-dossier-consistency; reuse=extend; change=agent
  harness doctor rejects stale dossier closure claims for closed residue; facet:surface=governance;
  facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No new command-plane surface.
  - Existing `repo.check.governance.agent-harness` becomes stricter only for known stale dossier
    statements tied to closed residue ids.
