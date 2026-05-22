# Design: Align OpenSpec Skill Closeout Contract

---

## Decision

Treat OpenSpec closeout checks as a single skill contract obligation, not as prose-only guidance.
The OpenSpec governance skill body can explain the workflow, but the activation contract must expose
the executable obligations and the proof ledger must validate that those command surfaces remain
available.

Do not introduce a separate closeout registry. The existing SSOT surfaces remain:

- `SKILL.md` for agent-readable workflow.
- `.config/tooling/repo/skill_activation_contracts.toml` for activation obligations.
- `.config/tooling/repo/skill_proofs.yaml` for proof cases.

---

## Proof

- `skill-proof` proves the closure case includes the live-spec-diff command.
- `skill-activation` proves activation obligations still resolve.
- OpenSpec strict validation proves the live agent-surface contract.
