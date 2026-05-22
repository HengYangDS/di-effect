# Proposal: Harden Archive Live-Spec Scope

---

## Why

The official archive flow can materialize live spec edits as part of moving a completed change into
history. The existing repo-local guard catches accidental scenario deletion, but it does not prove
that every changed live spec belongs to the archived or active change. That leaves a systemic gap:
an archive run can overwrite unrelated live-spec material and still pass if no scenario heading was
deleted.

---

## What Changes

In scope:

- Extend the live-spec diff guard so each changed live capability spec requires a same-capability
  changed delta spec under `openspec/changes/**/specs/`.
- Keep the existing explicit REMOVED/RENAMED scenario-deletion guard.
- Update the archive skill and proof contract so agents run both archive-layout and live-spec scope
  validation after archive.

Out of scope:

- Replacing official OpenSpec archive semantics.
- Adding a second archive command or manual archive workflow.
- Reworking unrelated skill activation families.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-scope; reuse=extend; change=archive closeout
  validates that live spec edits are scoped to matching changed delta capability specs

---

## Impact

- Affected code/tests:

  - `di-effect repo openspec check live-spec-diff`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/live_spec_diff.py
    ```

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_live_spec_diff.py`
  - `skills/openspec-change-archive/SKILL.md`
  - `.config/tooling/repo/skill_proofs.yaml`

- Interfaces, migrations, or operational risks:

  - Existing archive flows keep the same command surface.
  - A live spec edit without a matching changed delta now fails before closeout.
