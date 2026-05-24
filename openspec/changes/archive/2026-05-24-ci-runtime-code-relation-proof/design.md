# Design: CI Runtime Code Relation Proof

---

## Context

`di-effect-ci-runtime-parity-diagnosis` owns remote, hosted, emulator, runner, artifact/cache,
bootstrap, and runtime parity drift. Some of those repairs naturally touch package code or tests,
but that does not make ordinary code implementation the semantic owner of the task.

The existing `hosted-ci-bootstrap-drift` proof already described a GitHub `act` bootstrap failure
that passes locally. It is the narrowest existing proof surface to express the real relation with
`di-effect-code-change-implementation`.

## Decision

Convert `hosted-ci-bootstrap-drift` to `composition_activation`.

- The suite remains `di-effect-ci-runtime-parity-diagnosis`.
- `expected_primary_skill` is `di-effect-ci-runtime-parity-diagnosis`.
- `expected_supporting_skills` includes only `di-effect-code-change-implementation`.
- Acceptance names the boundary: CI runtime parity owns runner divergence; code-change
  implementation supports package/test edits.

## Alternatives

- Add a new composition proof case.

  Rejected because the existing hosted bootstrap drift case is already the same behavioral shape.
  Converting it proves the relation without growing the ledger.
- Change the activation contract.

  Rejected because the relation is already declared and semantically valid. The missing surface is
  behavioral proof, not ownership.

## Validation

- `di-effect repo opportunity skill-proof --check --fail-on-findings`
- `di-effect repo opportunity skill-scan --check`
- `di-effect control-plane check skill-activation --working-tree-scope --verbose`
- `di-effect repo openspec official validate ci-runtime-code-relation-proof --strict
  --no-interactive`
- `di-effect repo openspec check spec-deltas`
- `di-effect docs check fast .config/tooling/repo/skill_proofs.yaml
  openspec/specs/agent-surface-contracts/spec.md
  openspec/changes/ci-runtime-code-relation-proof/proposal.md
  openspec/changes/ci-runtime-code-relation-proof/design.md
  openspec/changes/ci-runtime-code-relation-proof/tasks.md
  openspec/changes/ci-runtime-code-relation-proof/specs/agent-surface-contracts/spec.md`
- `di-effect policy run --profile fast-cached --working-tree-scope`
