# Design: OpenSpec Knowledge Relation Proof

---

## Context

`di-effect-openspec-governance` owns repository-specific OpenSpec lifecycle semantics, capability
boundaries, delta specs, validation, and archive behavior. `di-effect-knowledge-surface-governance`
owns docs/rules governance obligations such as metadata, naming, registry links, and docs checks.

`docs/dec/accepted/dec-001-open-spec-governance.md` deliberately sits in both activation surfaces.
It is the accepted DEC for OpenSpec governance and a governed documentation surface.

## Decision

Extend `openspec-governance-propose-composition` instead of adding a new proof case.

- The suite remains `di-effect-openspec-governance`.
- `expected_primary_skill` remains `di-effect-openspec-governance`.
- `expected_supporting_skills` adds `di-effect-knowledge-surface-governance`.
- `openspec-change-propose` remains the shared action helper.
- Acceptance names the boundary: OpenSpec governance owns semantics, while knowledge-surface
  governance supports DEC metadata and docs obligations.

## Alternatives

- Add a new composition proof case.

  Rejected because the existing propose composition case already exercises OpenSpec governance with
  a shared action helper. Extending it covers the real DEC overlap without growing the ledger.
- Make knowledge-surface governance primary for the DEC.

  Rejected because this DEC governs OpenSpec semantics. Documentation governance supports the DEC
  surface but should not own OpenSpec lifecycle meaning.

## Validation

- `di-effect repo opportunity skill-proof --check --fail-on-findings`
- `di-effect repo opportunity skill-scan --check`
- `di-effect control-plane check skill-activation --working-tree-scope --verbose`
- `di-effect repo openspec official validate openspec-knowledge-relation-proof --strict
  --no-interactive`
- `di-effect repo openspec check spec-deltas`
- `di-effect docs check fast .config/tooling/repo/skill_proofs.yaml
  openspec/specs/agent-surface-contracts/spec.md
  openspec/changes/openspec-knowledge-relation-proof/proposal.md
  openspec/changes/openspec-knowledge-relation-proof/design.md
  openspec/changes/openspec-knowledge-relation-proof/tasks.md
  openspec/changes/openspec-knowledge-relation-proof/specs/agent-surface-contracts/spec.md`
- `di-effect policy run --profile fast-cached --working-tree-scope`
