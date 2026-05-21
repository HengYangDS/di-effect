# Design: Skill Relation Proof Coverage

---

## Decisions

### Activation Contracts Remain The Relation Authority

Relation coverage reads the normalized activation contract rows. It does not define relation
ownership, composition permission, or conflict semantics. The report only asks whether the proof
ledger has cases that exercise declared relations.

### Required Relation Proof Is Narrow

`supports` and `excludes` relations are required proof surfaces because they encode directed support
or conflict semantics. Missing proof for those relations emits warning findings and task rows.

`may_coactivate` is reported but not made required. That relation is broad and often symmetric; a
blocking or warning requirement for every coactivation pair would create noise before the portfolio
has evidence that every pair needs behavioral proof.

### Proof Cases Map To Relations

`composition_activation` proves:

- a `may_coactivate` pair between `expected_primary_skill` and each supporting skill.
- a `supports` relation from each supporting skill to `expected_primary_skill`.

`conflict_resolution` proves an `excludes` pair between `expected_primary_skill` and each forbidden
skill.

### Task Projection Keeps Findings Actionable

`skill-proof-sync` now projects `proof_relation_uncovered` findings into
`skill_relation_proof_coverage` task rows. The task row preserves the source finding, source skill,
relation kind, target skill, status, and proof cases.

---

## Alternatives Considered

- Require all `may_coactivate` relations to have proof immediately. Rejected because it would turn
  broad allowed coactivation into noisy backlog.
- Add relation metadata to each proof case outside the existing proof case fields. Rejected because
  `expected_primary_skill`, `expected_supporting_skills`, and `forbidden_skills` already carry the
  needed semantics.
- Put relation coverage in `skill-scan`. Rejected because this is behavioral proof posture, not
  structural skill cleanliness.

---

## Validation

- Unit tests cover uncovered support relations, composition-covered support relations, Markdown
  rendering, and task projection.
- Existing skill proof, skill activation, OpenSpec, docs, and changed-test gates validate
  integration.
