# Delta: OpenSpec Delta Archive Consistency

---

## MODIFIED Requirements

### Requirement: Live Spec Diff Guards Scenario Retention

Repo-local OpenSpec validation MUST check changed archived delta requirement semantics against the
current live capability spec before local closeout.

#### Scenario: changed archived deltas match live requirement headings

- GIVEN an archived delta spec is part of the current changed path set
- WHEN `di-effect repo openspec check live-spec-diff` evaluates the checkout
- THEN archived `ADDED Requirements` and `MODIFIED Requirements` entries MUST name requirements
  present in the matching live capability spec
- AND archived `REMOVED Requirements` entries MUST name requirements absent from the matching live
  capability spec
- AND archived `RENAMED Requirements` `- TO:` targets MUST name requirements present in the matching
  live capability spec
- AND the guard MUST NOT scan all historical archives outside the current changed path set
