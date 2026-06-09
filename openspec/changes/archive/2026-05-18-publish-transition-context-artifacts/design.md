# Design: Publish Transition Context Artifacts

---

## Context

The current local filesystem transition runtime already has a bounded evidence sink and writes
state, advice, proof, evidence bundle, Chronicle, and outcome projection artifacts. Workcell and
capsule payloads are built in tooling after the runtime outcome exists, because they combine plan,
execution, run, outcome, provider membrane, mutation gate, and next-action state.

That means artifact publishing belongs in `profile_flow.running`, not in `di-effect-contracts` or
the governance filesystem adapters.

## Decisions

1. Publish only for successful `local-filesystem` apply runs because that is the explicit IO
   closure.
1. Store artifacts under the selected evidence sink:

   - `workcells/<run-id>.json`
   - `capsules/<run-id>.json`

1. Keep refs out of `outcome.evidence_bundle.evidence_refs`; workcell/capsule refs are context refs,
   not proof evidence refs.
1. Return refs in both:

   - `transition_context_refs`
   - `local_runtime.workcell_refs` / `local_runtime.capsule_refs`

1. Include workcell refs inside capsule `deep_context_refs` so the capsule can lead an agent back to
   deeper context without embedding that context.

## Boundaries

- No provider execution, mutation, rollback, or persistence authority is added.
- No advice JSON or state snapshot payload is embedded into the capsule.
- No contracts-layer IO is introduced.
- Missing or non-local runtime payloads continue to return empty context refs.

## Proof Plan

- Assert local filesystem apply writes workcell and capsule artifacts.
- Assert those refs exist in the run payload and local runtime payload.
- Assert capsule deep context refs include the workcell artifact ref.
- Assert existing evidence refs remain six role-specific runtime artifacts.
- Run focused tests, Ruff, mypy, ty, runtime-floor compatibility, OpenSpec strict validation, and strict
  push.
