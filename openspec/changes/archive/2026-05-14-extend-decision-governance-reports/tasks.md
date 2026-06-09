# Tasks: Extend decision governance reports

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-05-14

---

## Implementation

- [x] 1. Add ADR/DEC staleness reporting for review age, archived OpenSpec references, and missing
  linked paths.
- [x] 2. Add changed-target drift radar for implementation/spec/command changes governed by decision
  edges.
- [x] 3. Extend decision trace with command, OpenSpec capability, process-surface, package, and
  grouped summary lenses.
- [x] 4. Extend authoring dry-run output with generated-artifact preflight and impact/evidence
  guidance.
- [x] 5. Add high-authority ADR/DEC five-column spot-check reporting.
- [x] 6. Strengthen authority-overlap detection in `decision-boundary`.
- [x] 7. Add local closeout evidence-bundle generation.

---

## Validation

- [x] 8. Add focused unit tests for the new reports, trace filters, dry-run preflight, and boundary
  overlap detection.
- [x] 9. Refresh generated decision artifacts.
- [x] 10. Run focused decision commands and the ADR/DEC closeout gate bundle.
- [x] 11. Run task policy before local closeout.
- [x] 12. Rebase onto latest `dev`, resolve decision-governance conflicts, and rerun focused
  rollback, type, formatting, module-layout, and pre-floor Python compatibility checks.
