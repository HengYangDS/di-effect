# Design: Align Transition Local Observe/Advise

---

## Context

`GovernanceRuntimeAdapters` already defines a single adapter membrane with state scanner, advice
producer, proof runner, evidence publisher, Chronicle publisher, and projection publisher roles.
`external-run --filesystem-runtime` now injects all six roles. The shared transition local apply
closure reused only the proof/evidence/Chronicle/projection part, so capability workcells did not
get the same bounded observe/advise context.

The current LTS target is not provider automation. The useful improvement is making the local
closure more complete and easier to consume while preserving runtime floor constraints and
fail-closed runtime semantics.

## Decisions

1. Reuse `FilesystemStateScanner` and `FilesystemAdviceProducer` from the existing concrete
   filesystem observe module instead of creating a second capability-specific scanner or advice
   implementation.
1. Inject state and advice in the shared transition local filesystem runtime before proof execution,
   matching the existing `run_governance_runtime_adapters` order.
1. Write state/advice under the selected profile evidence sink as `state/` and `advice/` sibling
   folders so all local apply artifacts are discoverable from one sink.
1. Keep workcell and capsule projections additive: include `state_did_scan` and `advice_did_run`
   flags without changing provider, mutation, rollback, block, or auto authority.
1. Fix external governance state sink placement to use the profile-declared evidence sink so its
   README promise and runtime refs agree.

## Boundaries

- State snapshots and advice artifacts are evidence refs, not provider state.
- Advice remains deterministic and local; no model/provider call is introduced.
- The local apply closure still mutates no repository files except the explicit local evidence
  artifacts.
- No compatibility aliases, forwarding wrappers, or deprecated surfaces are introduced.

## Proof Plan

- Update transition profile flow tests to require state/advice refs and runtime flags for capability
  local apply.
- Update external governance CLI tests to require state refs under the selected evidence sink.
- Run focused unit tests for governance, transition profile flow, and transition runtime contracts.
- Run focused quality, runtime-floor compatibility, OpenSpec validation, archive layout, and diff
  hygiene.
