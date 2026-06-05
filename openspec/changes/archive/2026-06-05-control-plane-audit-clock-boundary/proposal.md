# Proposal: Control Plane Audit Clock Boundary

---

## Why

The OpenSpec control-plane audit report builder already requires an explicit `generated_at`, but the
CLI runtime supplies that timestamp through a stdlib wall-clock helper. That leaves a terminal
runtime shell outside the core `Clock` boundary even though it is constructing a generated evidence
timestamp.

This change keeps the audit report builder as a projection helper and moves the runtime time
decision to the CLI boundary through the existing core clock bridge.

## What Changes

In scope:

- Bind `di_effect_tooling.repo.openspec_spec.cli.control_plane_audit._run()` to the core `Clock`
  boundary when constructing the audit report timestamp.
- Preserve `build_control_plane_audit_payload(generated_at=...)` as the report projection contract.
- Preserve the existing canonical `Z` timestamp shape by formatting the injected clock value with a
  pure UTC formatter.
- Add deterministic unit coverage proving the generated JSON payload uses an injected clock.

Out of scope:

- No change to `build_control_plane_audit_payload()` semantics.
- No new OpenSpec audit runtime manager, event bus, Chronicle writer, or provider abstraction.
- No broad migration of unrelated OpenSpec report timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=control-plane-audit-clock-boundary; reuse=extend; change=make the
  OpenSpec control-plane audit CLI supply generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/control_plane_audit.py
  tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_control_plane_audit.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `_run()` gains a keyword-only `clock` injection point for deterministic tests.
  - Normal command execution uses the existing core `system_clock()` bridge.
  - Audit report builder semantics stay unchanged.
