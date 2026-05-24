# Design: Agent Workspace Docs Relation Proof

---

## Context

`di-effect-agent-workspace-bootstrap` owns role matrix, provider/profile tuple, workspace substrate,
and bootstrap readiness. `di-effect-knowledge-surface-governance` owns docs/rules governance,
metadata, registry, and doc validation obligations.

`docs/operations/agentic-workspace.md` is deliberately in both activation surfaces. The path gives
workspace bootstrap its tracked guide while still requiring documentation governance when the guide
changes.

## Decision

Extend `bootstrap-profile-infra-composition` instead of adding another proof case.

- The suite remains `di-effect-agent-workspace-bootstrap`.
- `expected_primary_skill` remains `di-effect-agent-workspace-bootstrap`.
- `expected_supporting_skills` adds `di-effect-knowledge-surface-governance`.
- Acceptance names the boundary: workspace bootstrap owns role matrix and provider/profile
  readiness, while knowledge-surface governance supports docs obligations.

## Alternatives

- Add a new composition proof case.

  Rejected because the existing workspace composition case already represents the multi-surface
  bootstrap shape. Extending it covers the real path overlap without growing the ledger.
- Move the guide fully to knowledge-surface governance.

  Rejected because the guide is the tracked bootstrap authority for workspace substrate behavior.
  Documentation governance supports format and registry obligations, not the semantic bootstrap
  owner.

## Validation

- `di-effect repo opportunity skill-proof --check --fail-on-findings`
- `di-effect repo opportunity skill-scan --check`
- `di-effect control-plane check skill-activation --working-tree-scope --verbose`
- `di-effect repo openspec official validate agent-workspace-docs-relation-proof --strict
  --no-interactive`
- `di-effect repo openspec check spec-deltas`
- `di-effect docs check fast .config/tooling/repo/skill_proofs.yaml
  openspec/specs/agent-surface-contracts/spec.md
  openspec/changes/agent-workspace-docs-relation-proof/proposal.md
  openspec/changes/agent-workspace-docs-relation-proof/design.md
  openspec/changes/agent-workspace-docs-relation-proof/tasks.md
  openspec/changes/agent-workspace-docs-relation-proof/specs/agent-surface-contracts/spec.md`
- `di-effect policy run --profile fast-cached --working-tree-scope`
