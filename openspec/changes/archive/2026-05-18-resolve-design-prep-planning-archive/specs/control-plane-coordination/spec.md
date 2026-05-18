# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Design-Prep Planning Archive Resolutions Stay Evidence-Only

Historical planning archive material from the retained design-prep quarry MUST remain evidence-only
when current planning authority already resolves conflicts in favor of active blueprint documents.

#### Scenario: planning archive quarry paths close through tracked decisions

- GIVEN retained design-prep terminal entries are under `docs/planning/archive/` or
  `docs/planning/ecosystem/archive/`
- AND current planning guidance declares those archive surfaces historical when they conflict with
  active operations blueprints
- WHEN tracked design-prep resolutions classify those paths with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND the default triage report MUST exclude those paths from open follow-up buckets
- AND the retained design-prep worktree MUST NOT be mutated
