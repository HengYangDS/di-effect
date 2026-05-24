# Proposal: Agent Workspace Docs Relation Proof

---

## Why

The activation contract declares that `di-effect-agent-workspace-bootstrap` can coactivate with
`di-effect-knowledge-surface-governance`. This is a concrete overlap: the tracked
`docs/operations/agentic-workspace.md` guide is both the workspace bootstrap authority and a
governed knowledge surface.

The existing workspace composition proof already covers MCP profile projection and repo baseline
evidence. It can also prove the documentation boundary without adding another proof case, as long as
workspace bootstrap remains the primary owner and knowledge-surface governance stays a supporting
documentation obligation.

## What Changes

In scope:

- Extend the existing workspace composition proof to include the tracked agentic workspace guide.
- Add `di-effect-knowledge-surface-governance` as a supporting skill in that case.
- Add an OpenSpec scenario that keeps workspace guide relation proofs bootstrap-owned.

Out of scope:

- Adding a new skill, registry, relation field, or proof case.
- Changing activation contract relation semantics.
- Changing workspace bootstrap or docs implementation behavior.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-relation-coverage; reuse=extend; change=agent
  workspace guide relation proofs MUST preserve agent workspace bootstrap as the primary owner while
  knowledge-surface governance supports documentation obligations; facet:surface=skills,docs;
  facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI, schema, activation contract, or runtime behavior changes.
  - Proof case count stays flat; one existing composition case gains one supporting skill.
  - Relation coverage increases for an already declared optional coactivation edge.
