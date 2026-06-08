## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

`skill-proof` MUST compare activation-contract skill relations with proof cases that exercise those
relations. Declared `supports` and `excludes` relations MUST require proof. Declared
`may_coactivate` relations SHOULD require proof when recommendation signals show high-risk
interaction, including overlapping activation path globs. Relation proof acceptance MUST name the
boundary it proves so proof rows are not merely descriptive relation metadata.

#### Scenario: OpenSpec DEC relation proofs stay governance-owned

- GIVEN `di-effect-openspec-governance` declares coactivation with
  `di-effect-knowledge-surface-governance` for accepted OpenSpec governance DEC updates
- WHEN `.config/tooling/repo/skill_proofs.toml` proves an OpenSpec governance proposal that also
  refreshes `docs/decisions/dec/accepted/dec-001-open-spec-governance.md`
- THEN the composition case MUST be owned by the `di-effect-openspec-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-openspec-governance`
- AND `di-effect-knowledge-surface-governance` MUST appear only as a supporting skill for governed
  DEC metadata and documentation obligations
