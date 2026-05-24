# Proposal: Skill Portfolio OpenSpec Relation Proof

---

## Why

The activation contract declares that `di-effect-skill-portfolio-governance` can coactivate with
repo-specific OpenSpec governance and the shared `openspec-change-*` lifecycle action skills.
Current proof artifacts show those relations as optional but uncovered.

That leaves a common governed workflow under-proven: a skill portfolio change often needs an
OpenSpec explore, propose, apply, or archive lifecycle action, but the proof ledger does not yet
show that skill portfolio governance remains the semantic owner while OpenSpec skills stay lifecycle
helpers.

---

## What Changes

In scope:

- Add one primary-owned composition proof for skill portfolio changes that use OpenSpec governance
  and shared OpenSpec lifecycle action helpers.
- Add an OpenSpec delta scenario that keeps this composition primary-owned by skill portfolio
  governance.
- Regenerate skill proof artifacts and validate skill opportunity, activation, OpenSpec, docs, and
  policy gates.

Out of scope:

- Adding a new skill, registry, or relation authority.
- Changing activation contract relation semantics.
- Making optional relation coverage a closeout blocker for every declared `may_coactivate` pair.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-relation-coverage; reuse=extend; change=skill
  portfolio governance relation proofs MUST preserve skill portfolio as the primary owner when
  OpenSpec governance and OpenSpec lifecycle action skills support governed skill portfolio changes;
  facet:surface=skills,docs; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - skill proof artifacts under `var/artifacts/skills/`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI, schema, or activation contract shape changes.
  - Relation proof coverage increases for already declared optional coactivation rows.
  - The proof remains non-executing static evidence; it does not replace activation contracts as
    relation authority.
