# Proposal: Add Skill Provenance Gate

---

## Why

Public skill ecosystems increasingly treat skills as installable, shareable units. That raises a
different risk from normal stale documentation: a tracked skill can instruct agents to import
third-party skill text without declaring provenance, review, pinning, or approval boundaries.

The repo already mines meta-skill safety evidence, but tracked skill guidance itself needs a narrow
structural gate so unsafe external-skill adoption instructions are caught during normal `skill-scan`
closeout.

---

## What Changes

In scope:

- Add a structural `skill-scan` issue for external skill adoption guidance that lacks provenance or
  trust-boundary language.
- Keep the scan phrase-based and narrow so ordinary GitHub CI or source-code mentions do not trigger
  it.
- Document external skill provenance as a supply-chain boundary in skill-evolution guidance.
- Add an OpenSpec scenario under the existing skill opportunity discovery requirement.

Out of scope:

- Installing or reviewing any external skill source.
- Creating a full third-party skill registry.
- Replacing evidence-backed `evidence_meta_skill` safety candidates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-external-provenance-gate; reuse=extend; change=skill
  opportunity scanning MUST flag tracked skill guidance that mentions external skill adoption
  without provenance or trust-boundary terms; facet:surface=skills,cli;
  facet:lifecycle=validation,runtime

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`][ref-2]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-3]
  - [`skills/di-effect-skill-evolution-ops/SKILL.md`][ref-4]
  - [`skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md`][ref-5]

- Interfaces, migrations, or operational risks:

  - Current tracked skills remain clean because they either avoid external skill adoption guidance
    or name trust-boundary terms.
  - Future skill text that recommends external skill sources must carry provenance, review, pinning,
    approval, checksum, or allowlist language.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-4]: ../../../../skills/di-effect-skill-evolution-ops/SKILL.md
[ref-5]: ../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md
