# Proposal: Skill Portfolio Code Relation Proof

---

## Why

The skill portfolio suite already contains a `multilingual-evidence-mining` proof case that asks
agents to harden scanner or runtime evidence handling. That task shape normally touches
package-owned code and focused tests, but before this change the proof named only
`di-effect-skill-portfolio-governance`.

That leaves the relation with `di-effect-code-change-implementation` under-proven. The important
boundary is not whether code changes happen; it is that skill taxonomy, proof semantics, and
activation contracts remain owned by skill portfolio governance while code-change implementation is
only the supporting package/test workflow.

---

## What Changes

In scope:

- Convert the existing multilingual evidence mining proof into a composition case.
- Keep `di-effect-skill-portfolio-governance` as the expected primary skill.
- Add `di-effect-code-change-implementation` as the supporting skill for package and test edits.
- Add an OpenSpec delta scenario that fixes this primary/supporting boundary.

Out of scope:

- Adding a new skill, registry, relation field, or proof case.
- Changing activation contract relation semantics.
- Changing scanner or proof runtime implementation.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-relation-coverage; reuse=extend; change=skill
  portfolio scanner/runtime implementation proofs MUST preserve skill portfolio as the primary owner
  while code-change implementation supports package and test edits; facet:surface=skills,docs;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI, schema, or activation contract shape changes.
  - Proof case count stays flat; one existing case becomes a composition proof.
  - Relation coverage increases for an already declared optional coactivation edge.
