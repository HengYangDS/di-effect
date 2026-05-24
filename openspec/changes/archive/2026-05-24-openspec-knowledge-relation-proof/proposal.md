# Proposal: OpenSpec Knowledge Relation Proof

---

## Why

The activation contract declares that `di-effect-openspec-governance` can coactivate with
`di-effect-knowledge-surface-governance`. This is a concrete tracked overlap:
`docs/dec/accepted/dec-001-open-spec-governance.md` is both the accepted OpenSpec governance DEC and
a governed knowledge surface under `docs/**`.

The important boundary is ownership. OpenSpec governance owns the lifecycle and capability
semantics; knowledge-surface governance supports DEC metadata, naming, links, and documentation
checks.

## What Changes

In scope:

- Extend the existing OpenSpec propose composition proof with knowledge-surface support.
- Keep `di-effect-openspec-governance` as the expected primary skill.
- Keep `openspec-change-propose` as the shared action helper.
- Add an OpenSpec scenario that fixes the OpenSpec DEC primary/supporting boundary.

Out of scope:

- Adding a new skill, registry, relation field, or proof case.
- Changing activation contract relation semantics.
- Changing OpenSpec, docs, or DEC implementation behavior.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-relation-coverage; reuse=extend; change=OpenSpec
  DEC relation proofs MUST preserve OpenSpec governance as the primary owner while knowledge-surface
  governance supports governed DEC metadata and documentation obligations;
  facet:surface=skills,docs; facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI, schema, activation contract, or runtime behavior changes.
  - Proof case count stays flat; one existing composition case gains one supporting skill.
  - Relation coverage increases for an already declared optional coactivation edge.
