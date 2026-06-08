# Proposal: Broad Ty Type Hygiene

---

## Why

The broad fast-cached policy lane reached `ty` and exposed dynamic typing ambiguity in two
proof-owned command/runtime helpers. The DocOS relation-integrity check read runtime ledger payloads
through bare `dict` guards, and the package build-target sync command passed a
`RuntimeNamespace`-narrow runner to a command helper that accepts an `object` runner contract.

## What Changes

In scope:

- Normalize DocOS ledger relation payloads into `dict[str, object]` records before keyed access.
- Align package build-target sync runner typing with `build_check_command`.
- Add proof-lane coverage that broad `ty` findings in command/runtime helpers should be fixed at the
  local dynamic boundary instead of hidden.

Out of scope:

- Changing DocOS registry relation semantics.
- Changing package build-target rendering or command behavior.
- Changing `ty` version pinning or policy batching.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=broad-ty-type-hygiene; reuse=extend; change=Broad ty lane findings
  in proof-owned dynamic payload and command runner boundaries must be resolved through local typed
  adapters that preserve behavior; facet:lifecycle=validation; facet:surface=schema;
  facet:authority=repo-local

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/docs/governance/registry/relation_integrity.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build/sync_targets.py`
- `openspec/specs/proof-lane-execution/spec.md`
