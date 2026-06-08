# Delta for repo-ontology-governance

---

## ADDED Requirements

### Requirement: Semantic Accuracy Closeout Reuses Canonical Gates

Repo-wide semantic accuracy work MUST close out through existing semantic naming, identifier review,
retired-term, Markdown reference-label, OpenSpec, and DocOS gates rather than introducing
phase-specific aliases, compatibility wrappers, or ad hoc review labels.

#### Scenario: SSOT remains the single source of truth principle

- GIVEN a live governed surface uses `SSOT`
- WHEN semantic accuracy review evaluates that usage
- THEN the usage MUST be retained only where it means single source of truth
- AND labels such as `SSOT-<suffix>` MUST be retained only when the suffix names an actual governed
  truth surface or approval class
- AND generic `SSOT-*` codes MUST be replaced with the concrete domain semantic name

#### Scenario: ordinal and broad labels are narrowed before closeout

- GIVEN a live governed label, reference key, module name, structured key, or document marker uses a
  positional or broad term such as `ref-N`, `final`, `current`, or `owner`
- WHEN the existing semantic governance gates classify the term as inaccurate for that context
- THEN maintainers MUST replace it with the concrete domain role or delete the retired surface
- AND maintainers MUST NOT preserve the old term through aliases, forwarding shells, or
  compatibility exceptions

#### Scenario: closeout semantic batch proof uses canonical gates

- GIVEN a repo-wide semantic accuracy batch reaches its closeout phase
- WHEN maintainers validate local closeout
- THEN full semantic naming, identifier-review, retired-term, and Markdown reference-label checks
  MUST run before merge
- AND OpenSpec archive layout, official validation, live-spec diff, artifact path, and change
  completeness gates MUST pass
- AND DocOS registry, artifact control, toctree, fast documentation checks, and diff hygiene MUST
  pass
