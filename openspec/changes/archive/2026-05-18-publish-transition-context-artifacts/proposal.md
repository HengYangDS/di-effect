# Proposal: Publish Transition Context Artifacts

---

## Why

Transition workcells and context capsules are now the compact agent/human consumption shapes for
controlled transition runs. The local filesystem apply closure writes state, advice, proof,
evidence, Chronicle, and projection artifacts, but workcells and capsules still exist only inside
the returned payload or stdout rendering.

That leaves long-running agents and follow-up human handoffs without stable refs to the compact
context that should be used for resumption. The next step is to persist those compact context views
as bounded JSON artifacts alongside the existing local evidence sink.

---

## What Changes

In scope:

- Write transition workcell JSON and transition context capsule JSON under the selected local
  evidence sink for successful local filesystem apply runs.
- Return the generated refs in the run payload and local runtime payload.
- Include compact context-ref counts in run and capsule summaries.
- Keep contracts projection-only; no IO is added to `di-effect-contracts`.

Out of scope:

- Embedding advice rows or state payloads in the capsule.
- Provider execution, provider persistence, mutation, rollback, block mode, or auto mode.
- Changing evidence bundle refs or Chronicle/projection adapter behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-context-artifacts; reuse=extend; change=successful local filesystem
  transition runs MUST publish bounded workcell and capsule artifact refs for agent/human handoff;
  facet:surface=run-payload,cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/running.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`

- Interfaces and risks:

  - Additive JSON fields only.
  - The new artifacts are written only by the explicit local filesystem apply closure.
  - Existing `evidence_refs` stay unchanged so downstream evidence semantics do not inflate.
