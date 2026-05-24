# Design: Skill Portfolio Code Relation Proof

---

## Decision

Update the existing `multilingual-evidence-mining` case instead of adding another proof case.

The case already describes scanner/runtime evidence handling and targeted skill-opportunity tests,
so it is the correct proof surface for the `di-effect-skill-portfolio-governance` and
`di-effect-code-change-implementation` coactivation relation.

---

## Rationale

This keeps the proof ledger compact:

- The activation contract remains the relation authority.
- The proof ledger remains behavioral evidence.
- The semantic owner stays `di-effect-skill-portfolio-governance`.
- `di-effect-code-change-implementation` is supporting evidence for package and test edits only.

Adding a second near-duplicate composition case would increase proof volume without adding a new
task shape. Leaving the existing case as `positive_activation` would hide the real implementation
boundary when scanner or proof runtime code changes are required.

---

## Verification

Closeout requires:

- `di-effect repo opportunity skill-proof --check --fail-on-findings`
- `di-effect repo opportunity skill-scan --check`
- `di-effect control-plane check skill-activation --working-tree-scope`
- `di-effect repo openspec official validate skill-portfolio-code-relation-proof --strict`
- `di-effect repo openspec check spec-deltas`
- targeted Markdown checks for changed OpenSpec files
- changed-scope policy
