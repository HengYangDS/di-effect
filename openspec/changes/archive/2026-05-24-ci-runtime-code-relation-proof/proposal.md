# Proposal: CI Runtime Code Relation Proof

---

## Why

The activation contract declares that `di-effect-ci-runtime-parity-diagnosis` can coactivate with
`di-effect-code-change-implementation`, but that optional relation was still unproven.

This is a real boundary, not a proof-completeness exercise. Hosted or emulator CI bootstrap drift
can require package or test edits after the remote/runtime cause is classified. The primary owner
must stay CI runtime parity diagnosis, while code-change implementation only supports the
package/test patch.

## What Changes

In scope:

- Convert the existing hosted CI bootstrap drift proof into a composition case.
- Keep `di-effect-ci-runtime-parity-diagnosis` as the expected primary skill.
- Add `di-effect-code-change-implementation` as the supporting skill for package and test edits.
- Add an OpenSpec scenario that fixes the parity-owned primary/supporting boundary.

Out of scope:

- Adding new skills, registries, relation fields, or activation contract rows.
- Proving every optional coactivation relation.
- Changing scanner, proof runtime, CI implementation, or command behavior.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-relation-coverage; reuse=extend; change=CI runtime
  parity code-fix relation proofs MUST preserve CI runtime parity diagnosis as the primary owner
  while code-change implementation supports package and test edits; facet:surface=skills,docs;
  facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI, schema, activation contract, or CI behavior changes.
  - Proof case count stays flat; one existing positive case becomes a composition proof.
  - Relation coverage increases for an already declared optional coactivation edge.
