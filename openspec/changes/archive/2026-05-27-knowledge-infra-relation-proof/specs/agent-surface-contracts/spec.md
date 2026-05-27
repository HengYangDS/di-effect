# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

`skill-proof` MUST compare activation-contract skill relations with proof cases that exercise those
relations. Declared `supports` and `excludes` relations MUST require proof. Declared
`may_coactivate` relations SHOULD require proof when recommendation signals show high-risk
interaction, including overlapping activation path globs.

#### Scenario: knowledge project-surface relation proofs stay knowledge-owned

- GIVEN `di-effect-knowledge-surface-governance` declares coactivation with
  `di-effect-repo-infrastructure-governance` for root project-presentation work that mixes governed
  repository-facing prose with root or project-surface mechanics
- WHEN `.config/tooling/repo/skill_proofs.toml` proves updates to README, CHANGELOG, CONTRIBUTING,
  license, or GitLab project-facing guidance that also require repository baseline or root-surface
  validation evidence
- THEN the composition case MUST be owned by the `di-effect-knowledge-surface-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-knowledge-surface-governance`
- AND `di-effect-repo-infrastructure-governance` MUST appear only as a supporting skill for
  repository surface mechanics rather than replacing the knowledge-surface owner
