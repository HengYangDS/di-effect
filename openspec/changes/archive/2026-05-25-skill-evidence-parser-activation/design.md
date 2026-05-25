# Design: Skill Evidence Parser Activation

---

## Context

The skill portfolio contract already owns skill scanner semantics through `skill_*.py`,
`skill_proof/**`, proof ledgers, activation contracts, and tracked skill files. Recent structured
evidence parsers live in `repo/opportunity/evidence/**`, which is the same semantic surface but was
not included in the skill-portfolio activation globs.

---

## Goals / Non-Goals

**Goals:**

- Keep skill evidence parser behavior under the skill-portfolio owner.
- Preserve package editing discipline by keeping code-change implementation as support.
- Avoid adding a new skill or second routing registry.

**Non-Goals:**

- Change the parser algorithms.
- Change hook timing or remote CI evidence semantics.
- Change OpenSpec lifecycle or policy-run behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec change`, `validate`, and `archive` lifecycle semantics.

- Repo-local extensions retained:

  - `skill_activation_contracts.toml` as the skill subject and composition SSOT.
  - `skill_proofs.yaml` as the behavior proof ledger.

- Rejected parallel workflow:

  - A separate evidence-parser registry is rejected because it would duplicate activation contract
    ownership and weaken MECE routing.

---

## Decisions

- Extend the existing `di-effect-skill-portfolio-governance` activation path globs to include
  `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/**`.
- Add a composition proof case under the skill-portfolio suite so parser package edits remain
  primary-owned by skill-portfolio governance while code-change implementation supplies package and
  test discipline.

---

## Risks / Trade-offs

- Risk: broader activation could over-trigger skill-portfolio governance for ordinary package work.
  Mitigation: the new glob is limited to the evidence parser subpackage inside opportunity scanning.

---

## Migration Plan

- Update the activation contract and proof ledger.
- Validate targeted activation for the evidence parser paths.
- Run skill scan/proof and changed-scope gates.

---

## Open Questions

- None.
