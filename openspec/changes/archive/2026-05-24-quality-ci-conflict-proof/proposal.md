# Proposal: Quality CI Conflict Proof

---

## Why

`di-effect-quality-gate-triage` and `di-effect-ci-runtime-parity-diagnosis` now have clear prose
boundaries and composition proof, but their inverse conflict is still under-proven. A hosted CI
failure that reproduces locally with the same gate error is quality-gate triage, not CI runtime
parity drift.

This change records that decision as executable proof so the portfolio does not rely on chat memory
or prose when remote CI signals and local gate signals appear together.

---

## What Changes

In scope:

- Add a conflict-resolution proof case for local-reproduced CI gate failures.
- Add an `agent-surface-contracts` scenario that keeps the case owned by the quality-gate suite.
- Regenerate skill proof artifacts and validate skill activation gates.

Out of scope:

- No new skills, registries, proof ledgers, or per-skill eval files.
- No rename of the quality-gate or CI runtime parity skills.
- No change to CI templates, policy execution, or gate semantics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=quality-ci-skill-routing-conflict; reuse=extend; change=add a
  conflict proof invariant for CI failures that reproduce as identical local quality gate failures;
  facet:surface=skills

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`
  - `var/artifacts/skills/proof_report.json`
  - `var/artifacts/skills/proof_report.md`

- Interfaces, migrations, or operational risks:

  - The proof report should increase conflict-resolution coverage without changing activation
    contract ownership or relation declarations.
