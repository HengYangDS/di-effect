# Design: Governance Adapter Protocols

---

## Context

Current code already composes governance planning through `GovernanceTransitionRuntime`, invokes
optional runtime adapters through `run_governance_runtime_adapters`, and projects external
governance outcomes through `external_governance_outcome_payload`.

The missing current-LTS piece is not a new runtime. It is a clearer adapter membrane:

- adapter roles need named protocol contracts for humans, agents, and future typed API consumers;
- advice must be a first-class bounded ref stream, separate from scanning and proof execution; and
- all adapter output must keep flowing through evidence refs and metadata rather than expanding
  large payloads inline.

---

## Decisions

1. Keep `GovernanceRuntimeAdapters` source-compatible by leaving adapter slots as optional object
   fields.
1. Define role-specific `typing_extensions.Protocol` classes in small concrete adapter protocol
   modules so runtime-floor compatibility stays on the repository-approved typing backport and
   runtime orchestration remains below module-layout split triggers.
1. Declare `typing-extensions` as a direct `di-effect-governance` dependency and leave dependency
   grouping to the package pyproject SSOT formatter.
1. Add `advice_producer` as an optional slot invoked between state scanning and proof execution.
1. Accept both `produce_advice(...)` and `advise(...)` for advice adapters, matching the existing
   canonical-method-plus-short-method pattern used by scanner/proof/publisher adapters.
1. Store advice refs in the same places as other adapter refs: evidence bundle refs, backend refs,
   run metadata, outcome metadata, and external payload adapter refs.
1. Preserve fail-closed behavior: an absent adapter succeeds with no refs; a present adapter without
   a supported method returns `governance.runtime_adapter_failure`.

---

## Boundaries

- No adapter may imply provider execution, provider persistence, mutation, rollback, block mode, or
  auto mode.
- Protocols describe the current-LTS invocation contract only; concrete provider integrations remain
  downstream.
- Protocol modules are canonical direct import targets, not export-forwarding shells.
- Advice refs are references to bounded artifacts or external records, not embedded advice bodies.

---

## Proof Plan

- Unit tests for full adapter invocation and advice ref merging.
- Unit tests for the alternate `advise(...)` method name through external governance runtime.
- Unit tests for missing adapter method failure.
- Existing filesystem adapter tests remain the local proof/evidence closure guard.
- Strict type checks cover adapter failure coercion, Result unwrapping, and external payload
  evidence projections.
