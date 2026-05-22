# Proposal: Use Foundation Attrs For Archive Preservation

---

## Why

Remote policy rejected the archive preservation helper because it imported `dataclasses.dataclass`
directly. Governed tooling modules must use the canonical foundation attrs wrapper so portability
policy remains enforceable in hosted CI.

---

## What Changes

In scope:

- Replace the direct dataclass import in the archive preservation helper with
  `di_effect_foundation.runtime.attrs.frozen`.
- Add proof-baseline coverage that archive preservation helpers remain under the portability import
  policy.

Out of scope:

- Changing archive preservation behavior.
- Changing portability policy semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=archive-preservation-portability-imports; reuse=extend; change=archive
  preservation helpers use foundation attrs instead of direct dataclass imports

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/archive/preservation.py
    ```

  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI or behavior change.
  - Clears hosted policy portability import enforcement for the archive preservation helper.
