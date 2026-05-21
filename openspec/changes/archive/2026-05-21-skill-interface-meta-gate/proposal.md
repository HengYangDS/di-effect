# Proposal: Gate Skill Interface Metadata

---

## Why

Every tracked skill interface has a machine-doc sidecar, but the skill portfolio scanner currently
validates only the interface body. That leaves a split: DocOS treats the sidecar as machine
metadata, while `skill-scan` can still report a clean portfolio if the sidecar is missing or points
at the wrong schema.

The skill system should keep agent-facing interface metadata in the same structural closeout loop as
the interface file itself.

---

## What Changes

In scope:

- Require the interface metadata sidecar whenever a tracked skill has an interface file.
- Require the sidecar `schema_ref` to remain `resources/schema/docos/skill-interface.schema.json`.
- Emit deterministic `skill-scan` rows for missing sidecars and schema drift.
- Document the interface sidecar rule in skill-evolution guidance.

Out of scope:

- Replacing existing DocOS machine-doc registry checks.
- Validating every sidecar field or date.
- Introducing a new interface schema or host-specific metadata format.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-interface-sidecar-metadata; reuse=extend; change=skill
  opportunity scanning MUST validate the interface metadata sidecar and canonical skill-interface
  schema reference for tracked skills; facet:surface=skills,cli; facet:lifecycle=validation,runtime

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`][ref-2]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-3]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_skill_scan_interface_metadata.py`][ref-4]
  - [`skills/di-effect-skill-evolution-ops/SKILL.md`][ref-5]
  - [`skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md`][ref-6]

- Interfaces, migrations, or operational risks:

  - Current tracked skills already carry the canonical sidecar and remain clean.
  - Future interface edits must keep the sidecar present and pointed at the canonical schema.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-4]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_skill_scan_interface_metadata.py
[ref-5]: ../../../../skills/di-effect-skill-evolution-ops/SKILL.md
[ref-6]: ../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md
