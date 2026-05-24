# Design: Skill Portfolio OpenSpec Relation Proof

---

## Decision

Reuse the existing single proof ledger instead of adding a relationship file, registry, or new
skill. The activation contract already declares the allowed coactivation edges, and `skill-proof`
already measures relation coverage from that authority.

The implementation adds one composition case under the `di-effect-skill-portfolio-governance` suite.
That keeps the proof primary-owned by the semantic owner of skill evolution while naming OpenSpec
governance and `openspec-change-*` skills as supporting lifecycle helpers.

---

## Rationale

This follows the existing relation-proof rule:

- Composition authority stays in `.config/tooling/repo/skill_activation_contracts.toml`.
- Behavioral evidence stays in `.config/tooling/repo/skill_proofs.yaml`.
- Composition cases live under the expected primary skill suite.
- OpenSpec action skills support lifecycle steps; they do not become the owner of skill semantics.

Adding separate cases for every action would increase ledger size without adding distinct routing
evidence. A single full-lifecycle composition case proves the recurring governed workflow and covers
the declared coactivation edges without converting optional relations into broad mandatory coverage.

---

## Verification

Closeout requires:

- `di-effect repo opportunity skill-proof --check --fail-on-findings`
- `di-effect repo opportunity skill-scan --check`
- `di-effect control-plane check skill-activation --working-tree-scope`
- `di-effect repo openspec official validate skill-portfolio-openspec-relation-proof --strict`
- `di-effect repo openspec check spec-deltas`
- targeted Markdown checks for changed OpenSpec and proof guidance
- changed-scope policy
