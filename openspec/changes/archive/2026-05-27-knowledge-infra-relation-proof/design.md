# Design: Knowledge Infrastructure Relation Proof

---

## Context

The activation contract already declares that knowledge-surface governance may coactivate with repo
infrastructure governance. Current skill prose also says repo infrastructure work should use the
knowledge skill when docs or rules are primary. However, proof relation coverage still reports this
pair as uncovered, which leaves a high-frequency project-presentation boundary dependent on human
memory.

---

## Goals / Non-Goals

**Goals:**

- Prove one realistic knowledge-primary, repo-infrastructure-supported composition case.
- Keep relation authority in `.config/tooling/repo/skill_activation_contracts.toml`.
- Keep proof/eval centralized in `.config/tooling/repo/skill_proofs.toml`.

**Non-Goals:**

- Do not add a new skill or meta-skill.
- Do not move README/CHANGELOG/CONTRIBUTING ownership into generic infrastructure governance.
- Do not introduce a second proof ledger, database, policy engine, or format migration.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - `skill-proof` relation coverage from activation-contract relations.
  - `skill-scan` opportunity projection from the same canonical skill surfaces.

- Rejected parallel workflow:

  - A new marketplace-style skill registry or standalone evaluator would duplicate the existing
    activation contract and proof ledger without improving the boundary being proven.

---

## Decisions

- Add the composition case under `di-effect-knowledge-surface-governance` because the motivating
  prompt changes governed repository-facing prose first.
- Use `di-effect-repo-infrastructure-governance` only as a supporting skill because root/project
  surfaces have repository mechanics but do not become baseline config ownership.
- Extend `agent-surface-contracts` instead of creating a new capability because the behavior is
  relation proof coverage for tracked agent skills.

---

## Risks / Trade-offs

- Risk: The proof case could overstate coactivation and make docs-only edits look infrastructural.
  Mitigation: The prompt explicitly includes root/project-surface mechanics, while existing
  `docs-boundary` proof still forbids repo infrastructure for docs-only updates.
- Risk: Optional relation coverage can be over-optimized into noise. Mitigation: This is the only
  remaining uncovered declared relation and matches a recent real project-presentation workflow.

---

## Migration Plan

- Add the primary-owned composition case.
- Regenerate and check skill proof artifacts.
- Archive the OpenSpec change so the live spec records the boundary.

---

## Open Questions

- None.
