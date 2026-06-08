# Proposal: Broad Ty Dynamic Boundary Repair

---

## Why

The final broad policy pass exposed ty diagnostics on dynamic JSON-like payload validation. The
runtime behavior was correct, but ty inferred `Mapping[Never, Never]` after generic `Mapping`
checks, so string-key `.get(...)` calls failed under the Python 3.12 type proof lane.

## What Changes

- Narrow terminal agent capsule `counts` payloads to `Mapping[str, object]` before keyed lookup.
- Narrow proof-delivery contract pack row and promotion payloads to `Mapping[str, object]` before
  keyed lookup.
- Preserve the existing runtime validation behavior for missing mappings, empty mappings, blocker
  lists, and active-runtime-truth checks.

## Non-Goals

- No schema shape changes.
- No promotion semantics changes.
- No new terminal architecture or proof-delivery capability.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=terminal-agent-capsule-typing; reuse=extend; change=terminal
  agent capsule payload validation keeps dynamic count mappings typed as string-key payloads before
  count lookup; facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local
- `proof-lane-execution`: subject=proof-delivery-payload-typing; reuse=extend; change=proof-delivery
  contract pack validation keeps dynamic row and promotion mappings typed as string-key payloads
  before backend and promotion lookup; facet:lifecycle=validation; facet:surface=schema;
  facet:authority=repo-local

## Impact

- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/agent_capsule.py
  ```

- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/proof_graph/packet.py
  ```
