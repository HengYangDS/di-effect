# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract
and this repository's direct live capability model while permitting repo-local facet validation.

#### Scenario: fast policy includes live-spec retention guard

- GIVEN the fast policy governance slice is assembled
- WHEN OpenSpec validation checks are selected
- THEN the policy MUST include `di-effect repo openspec check live-spec-diff`
- AND the guard MUST share the same implementation used by archive closeout and promotion readiness

### Requirement: Live Spec Diff Guards Scenario Retention

Repo-local OpenSpec validation MUST detect accidental live-spec scenario deletion after archive or
manual spec edits.

#### Scenario: removal authorization must be a delta spec heading

- GIVEN a changed live spec removes one or more scenario headings
- AND changed proposal, design, or task text merely mentions `## REMOVED Requirements` or
  `## RENAMED Requirements`
- WHEN the live-spec diff guard evaluates the changed OpenSpec delta surface
- THEN it MUST ignore non-delta-spec mentions of those marker strings
- AND it MUST only treat exact second-level headings in changed OpenSpec delta spec files as removal
  or rename authorization
