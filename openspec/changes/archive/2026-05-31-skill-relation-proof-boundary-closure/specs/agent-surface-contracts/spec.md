## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

`skill-proof` MUST compare activation-contract skill relations with proof cases that exercise those
relations. Declared `supports` and `excludes` relations MUST require proof. Declared
`may_coactivate` relations SHOULD require proof when recommendation signals show high-risk
interaction, including overlapping activation path globs. Relation proof acceptance MUST name the
boundary it proves so proof rows are not merely descriptive relation metadata.

#### Scenario: relation proof acceptance names the boundary

- GIVEN `.config/tooling/repo/skill_proofs.toml` includes a `composition_activation` or
  `conflict_resolution` case with acceptance statements
- WHEN skill-scan or skill-proof validates the proof suite
- THEN composition acceptance MUST identify the primary authority and supporting/helper boundary
- AND conflict acceptance MUST identify the primary authority and conflict, forbidden, or exclusion
  boundary
- AND weak relation acceptance MUST be reported as a fail-level proof finding before closeout
