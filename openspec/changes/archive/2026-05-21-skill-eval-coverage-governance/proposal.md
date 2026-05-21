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
- Treat behavior-proof guidance as mandatory coverage and high-impact activation contracts as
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

  - skill eval coverage and report modules
  - opportunity command tests
  - skills README and skill-evolution reference

- Interfaces, migrations, or operational risks:

  - Report schema gains `coverage` rows and coverage summary counts.
  - Recommended coverage emits warning findings, not failing findings.
  - Closeout gates using `--fail-on-findings` remain compatible because they fail only on failing
    findings.
