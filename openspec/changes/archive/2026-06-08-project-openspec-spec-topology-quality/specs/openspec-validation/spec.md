# Delta: OpenSpec Spec Topology Quality

---

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST expose read-only topology diagnostics for duplicate live
spec requirement and scenario headings so repeated headings cannot masquerade as complete
MECE/SSOT/DRY coverage.

#### Scenario: duplicate headings inside one live spec are reported

- GIVEN a live capability spec contains duplicate `### Requirement:` or `#### Scenario:` headings
- WHEN repo-local OpenSpec validation evaluates live spec topology
- THEN the validation helper MUST report the duplicated heading title and path
- AND the diagnostic MUST remain read-only rather than mutating the spec

#### Scenario: duplicate scenario headings across capabilities are reported

- GIVEN two live capability specs contain the same `#### Scenario:` heading title
- WHEN repo-local OpenSpec validation evaluates live spec topology
- THEN the validation helper MUST report each affected path for that scenario title
- AND the diagnostic MUST preserve canonical capability ownership instead of merging owners

#### Scenario: scenario heading renames are explicit live-spec diff deltas

- GIVEN a changed live spec renames one or more `#### Scenario:` headings without removing the
  underlying scenario behavior
- WHEN `di-effect repo openspec check live-spec-diff` evaluates changed delta specs
- THEN the guard MUST accept matching `- FROM Scenario:` and `- TO Scenario:` markers under a
  changed delta spec
- AND it MUST continue to reject scenario heading removals that lack explicit removal, requirement
  rename, or scenario rename evidence
