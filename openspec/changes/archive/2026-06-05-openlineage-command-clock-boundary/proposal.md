# Proposal: OpenLineage Command Clock Boundary

---

## Why

The OpenLineage adapter already accepts an explicit `event_time`, but the sample emission command
calls it without passing one. That leaves the adapter to obtain wall-clock time locally, which
violates the whole-repo DI-Effect direction for terminal runtime paths: runtime time belongs at the
command or effect boundary, while provider adapters remain payload projections.

## What Changes

In scope:

- Bind `di-effect tools lineage emit-openlineage` to the core `Clock` boundary when constructing the
  sample event timestamp.
- Preserve the OpenLineage adapter's existing `event_time` contract instead of adding a new adapter
  dependency or provider entity.
- Add deterministic unit coverage proving the command emits the timestamp from an injected clock.

Out of scope:

- No new OpenLineage runtime manager, lineage event bus, Chronicle writer, or provider abstraction.
- No change to OpenLineage payload semantics beyond passing the already-supported `event_time`.
- No broad migration of unrelated time calls in tooling or governance.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=openlineage-command-clock-boundary; reuse=extend; change=make the
  OpenLineage command boundary supply event time from a core clock bridge; pressure=low;
  history=low; blast=single command and focused unit test;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/tools/lineage/emit_openlineage.py
  tests/unit/di_effect_tooling/tools/lineage/test_emit_openlineage.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - The command `main()` gains a keyword-only `clock` injection point for deterministic tests.
  - Normal CLI execution uses the existing core `system_clock()` bridge.
  - OpenLineage adapter payload semantics stay unchanged.
