# Proposal: Add Skill Eval Coverage Governance

---

## Why

`di-effect repo opportunity skill-eval` now proves present `eval.yaml` contracts, but the report
does not identify high-impact skills that lack eval coverage. That leaves the evolution mechanism
able to validate existing harnesses while still relying on manual review to find the next harness
candidate.

---

## What Changes

In scope:

- Add portfolio coverage rows to the skill-eval JSON and Markdown report.
- Classify each tracked skill as `covered`, `required`, `recommended`, or `optional`.
- Treat behavior-proof guidance as required coverage and high-impact activation contracts as
  recommended coverage.
- Keep recommended coverage as warnings so `--fail-on-findings` continues to block only failing
  findings.

Out of scope:

- Creating eval contracts for every recommended skill.
- Executing prompt or validation commands automatically.
- Replacing activation contracts as the routing coverage SSOT.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-eval-coverage; reuse=extend; change=skill eval reports
  MUST classify portfolio coverage for tracked skills while preserving activation contracts as the
  routing coverage SSOT; facet:lifecycle=runtime,validation; facet:surface=skills,cli,docs

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_coverage.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_report.py`][ref-2]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-3]
  - [`skills/README.md`][ref-4]
  - [`skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md`][ref-5]

- Interfaces, migrations, or operational risks:

  - Report schema gains `coverage` rows and coverage summary counts.
  - Recommended coverage emits warning findings, not failing findings.
  - Closeout gates using `--fail-on-findings` remain compatible because they fail only on failing
    findings.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_coverage.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_report.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-4]: ../../../../skills/README.md
[ref-5]: ../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md
