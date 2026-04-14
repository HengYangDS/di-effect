# Proposal: Land Tao System Kernel - Phase 4 Fold (Package Topology Convergence)

---

## Why

The repository currently has several "thin residue" packages that add no semantics but increase ontology inflation and dependency complexity. According to BP-026 Phase 4, these staging shells must be erased once their residue is fully absorbed into the kernel or stdlib.

---

## What Changes

In scope:

- Folding `di-effect-surface` into `di-effect-core.runtime.invocation`.
- Folding `di-effect-collections` (bidict) into `di-effect-stdlib.collections.bidict`.
- Folding `di-effect-text` (inflection, humanize) into `di-effect-stdlib.text.formatting`.
- Folding `di-effect-events` into `di-effect-orchestration.events`.
- Updating all governance configs to reflect the erased packages.
- Removing physical directories and migrating tests.

Out of scope:

- Consolidating large capability packages (e.g., `di-effect-data`, `di-effect-orchestration`) which is planned for later sub-phases of Phase 4.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one
active change at a time. Then make the reuse decision explicit with `reuse=`.

### Modified Capabilities

- `kernel-runtime`: subject=invocation; reuse=extend; change=Absorb protocol-neutral invocation context and scope binding from di-effect-surface.
- `stdlib-utilities`: subject=text-collections; reuse=extend; change=Absorb bidict, inflection, and humanize helpers from thin shell packages.
- `orchestration-events`: subject=events; reuse=extract; change=Absorb event sourcing and transport logic from di-effect-events.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-core/src/di_effect_core/runtime/invocation.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/collections/bidict.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/text/formatting.py`
  - `tests/unit/di_effect_core/runtime/test_invocation.py`
  - `tests/unit/di_effect_stdlib/collections/test_bidict.py`
  - `tests/unit/di_effect_stdlib/text/test_formatting.py`

- Interfaces, migrations, or operational risks:

  - Breaking changes for any external consumer relying on `di-effect-surface`, `di-effect-collections`, or `di-effect-text`. All internal consumers have been updated.
