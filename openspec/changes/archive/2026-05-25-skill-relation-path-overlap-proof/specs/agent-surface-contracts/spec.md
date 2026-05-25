# Agent Surface Contracts Delta: Skill Relation Path Overlap Proof

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

`skill-proof` MUST compare activation-contract skill relations with proof cases that exercise those
relations. Declared `supports` and `excludes` relations MUST require proof. Declared
`may_coactivate` relations SHOULD require proof when recommendation signals show high-risk
interaction, including overlapping activation path globs.

#### Scenario: overlapping activation paths recommend relation proof

- GIVEN two active skills declare a `may_coactivate` relation
- AND both skill contracts contain activation `path_globs`
- AND at least one source path glob overlaps at a segment boundary with at least one target path
  glob
- WHEN `di-effect repo opportunity skill-proof` builds relation coverage
- THEN the relation row MUST include `overlapping_activation_paths` in `recommendation_reasons`
- AND an uncovered relation with that reason MUST emit a `proof_relation_recommended` finding

#### Scenario: covered overlapping relation stays clean

- GIVEN two active skills declare a `may_coactivate` relation with overlapping activation
  `path_globs`
- AND a valid `composition_activation` proof case names one side as `expected_primary_skill` and the
  other side as an `expected_supporting_skills` entry
- WHEN `di-effect repo opportunity skill-proof --check --fail-on-findings` runs
- THEN the relation MUST be reported as covered
- AND it MUST NOT emit a relation finding for that overlap
