# Proposal: Add Skill Eval Coverage Sync

---

## Why

`di-effect repo opportunity skill-eval` now reports high-impact eval coverage gaps, but those rows
remain report-only. The skill evolution loop can see recommended coverage manually, yet `skill-sync`
projects only `opportunities.json` rows, so coverage backlog does not become a local task artifact.

---

## What Changes

In scope:

- Add `di-effect repo opportunity skill-eval-sync`.
- Project `eval_coverage_required` and `eval_coverage_recommended` findings from
  `var/artifacts/skills/eval_report.json` into `var/artifacts/skills/eval_tasks.json`.
- Keep the projection local-artifact-first with `--apply` and `--check` semantics matching existing
  opportunity sync commands.
- Document the MECE boundary between structural skill opportunities and eval coverage backlog.

Out of scope:

- Creating eval contracts automatically.
- Reclassifying coverage outside the skill-eval report.
- Projecting non-coverage eval findings in this slice.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-eval-coverage-sync; reuse=extend; change=skill eval
  coverage findings MUST be projectable into local task artifacts while preserving skill-eval as the
  coverage posture authority; facet:lifecycle=runtime,validation; facet:surface=skills,cli,docs

---

## Impact

- Affected code/tests:

  - skill eval sync and opportunity command modules
  - skill opportunity artifact registration
  - command-plane catalog entries
  - opportunity command tests
  - skill-evolution guidance

- Interfaces, migrations, or operational risks:

  - Adds a new public command-plane command and a new local runtime artifact path.
  - The new projection reads the eval report artifact; it does not mutate external providers.
  - The projection is coverage-only to avoid mixing eval case lint with structural skill
    opportunities.
