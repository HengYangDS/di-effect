# Design: Adapter Backed Observe Advise

---

## Context

Current code evidence shows three relevant paths:

1. `run_transition_profile_path(...)` already chooses `local-filesystem` when `--filesystem-runtime`
   is passed.
1. `_should_run_local_filesystem_runtime(...)` previously admitted only `effect_level == "apply"`.
1. `run_local_transition_filesystem_runtime(...)` already injects scanner, advice producer, proof
   runner, evidence publisher, Chronicle publisher, and projection publisher.

The missing piece is not a new adapter model. It is the transaction gate that lets explicit local
advise runs use the existing adapter-backed runtime without changing provider or mutation posture.

## Decisions

1. Treat `advise` and `apply` as the only current effect levels that may run the explicit local
   filesystem adapter closure.
1. Keep `dry-run` and projection-only `advise` side-effect-free, so existing low-risk inspection
   semantics remain stable.
1. Reuse the existing local filesystem runtime implementation instead of adding a second
   observe/advise runner.
1. Keep proof execution inside the local closure because the existing adapter membrane and external
   governance runtime already treat explicit proof commands as bounded local evidence. Profiles
   without replay commands still produce no proof refs.
1. Change local evidence summaries and Chronicle event names to use the actual effect level so
   `advise` artifacts do not falsely claim `apply`.
1. Extend the provider membrane from local `apply` to local `advise/apply`, but keep provider
   execution, provider persistence, mutation, rollback, block, and auto support false.
1. Move the default governance readiness capsule to `mutation-gate-promotion` so long-running agents
   do not loop on the now-landed adapter-backed observe/advise slice.

## Boundaries

- The filesystem runtime writes only bounded local artifacts under the selected evidence sink plus
  existing compact context artifacts.
- Advice refs and proof refs remain evidence refs, not provider state.
- No mutation path, rollback path, provider adapter, or target data engine is introduced.
- No compatibility aliases, forwarding shells, or Python 3.12-only syntax are introduced.

## Proof Plan

- Add focused profile-flow tests for `--effect-level advise --filesystem-runtime`.
- Add focused readiness tests for the current-support flag and new default governance slice.
- Re-run the transition profile-flow unit file.
- Run focused quality, runtime-floor compatibility, OpenSpec, archive-layout, and diff hygiene
  gates.
