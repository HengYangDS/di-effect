# Delta: OpenSpec Stable Anchor Diagnostics

---

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST detect normalized heading anchor collisions so live spec
requirement and scenario anchors remain stable for review, documentation, and delta references.

#### Scenario: normalized requirement anchor collisions are reported

- GIVEN one live capability spec contains two `### Requirement:` headings that normalize to the same
  anchor key
- WHEN `di-effect repo openspec check spec-topology` evaluates the live spec graph
- THEN the check MUST fail with the affected path and heading titles
- AND the diagnostic MUST remain read-only rather than mutating the spec

#### Scenario: normalized scenario anchor collisions are reported

- GIVEN one or more live capability specs contain `#### Scenario:` headings that normalize to the
  same anchor key
- WHEN `di-effect repo openspec check spec-topology` evaluates the live spec graph
- THEN the check MUST fail with the affected path and heading titles
- AND the diagnostic MUST preserve canonical capability ownership instead of merging owners
