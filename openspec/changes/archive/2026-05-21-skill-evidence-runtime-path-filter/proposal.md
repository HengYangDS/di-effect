# Proposal: Filter Runtime Paths From Skill Evidence Gaps

---

## Why

Skill evidence mining reads retained runtime evidence under `var/evidence/**`, but path mining can
also see runtime paths inside those evidence files. When those `var/**` paths repeat, the scanner
can emit false `uncovered_path_evidence` rows for local artifacts rather than tracked repository
surfaces.

---

## What Changes

In scope:

- Ignore `var/**` paths when deriving uncovered activation-coverage gaps from evidence text.
- Keep reading approved `var/evidence/**` and skill-history files as evidence sources.
- Add regression coverage for repeated runtime paths in evidence files.

Out of scope:

- Removing evidence mining from `var/evidence/**`.
- Changing unknown-skill or meta-skill mining.
- Adding activation contracts for untracked runtime artifact paths.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-runtime-path-filter; reuse=extend; change=skill
  evidence mining MUST ignore runtime `var/**` paths as uncovered activation-coverage candidates
  while still reading retained evidence files; facet:lifecycle=runtime,validation;
  facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`][ref-1]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-2]

- Interfaces, migrations, or operational risks:

  - No public CLI changes.
  - Existing evidence files remain readable; only candidate path classification changes.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py
[ref-2]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
