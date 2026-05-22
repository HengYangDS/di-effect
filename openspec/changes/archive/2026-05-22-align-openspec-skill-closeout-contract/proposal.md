# Proposal: Align OpenSpec Skill Closeout Contract

---

## Why

The OpenSpec governance skill now tells agents to run both archive-layout and live-spec-diff after
official archive closeout. The machine-readable activation contract still describes that closure
obligation generically, and the OpenSpec skill proof closure case only names archive-layout. That
creates a small split between the human skill body, activation obligations, and proof ledger.

---

## What Changes

In scope:

- Make the OpenSpec governance activation post-checks name the exact archive-layout and
  live-spec-diff commands.
- Make the OpenSpec governance proof closure case validate live-spec-diff.
- Add an agent-surface contract scenario requiring closeout obligations to stay synchronized across
  `SKILL.md`, activation contracts, and skill proofs.

Out of scope:

- Changing the live-spec diff implementation.
- Creating a new skill or changing OpenSpec archive behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-closeout-contract-alignment; reuse=extend; change=skill
  closeout obligations stay synchronized across skill bodies, activation contracts, and proof cases

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_activation_contracts.toml`
  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No command surface change.
  - Skill activation output becomes more precise for OpenSpec closeout work.
