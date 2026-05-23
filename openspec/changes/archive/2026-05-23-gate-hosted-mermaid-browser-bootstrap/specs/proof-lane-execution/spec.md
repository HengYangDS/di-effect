# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Hosted GitLab Proof Lanes Stay Within Runner-Safe Validation Scope

Hosted GitLab proof lanes MUST bootstrap the validation inputs they depend on, constrain change-
scoped documentation proof to changed docs, and avoid auto-selecting GitLab validator backends that
are not CI-safe in the hosted runner environment.

#### Scenario: hosted GitLab proof lanes avoid irrelevant Mermaid browser bootstrap

- GIVEN a hosted GitLab proof lane runs a fast changed-scope proof with a resolvable base/head
- WHEN the changed scope does not include Mermaid render configuration, Mermaid render code, CI
  bootstrap code, or Markdown files containing Mermaid fences
- THEN the lane MUST skip Chromium-compatible browser bootstrap before proof execution
- AND it MUST still install the browser fail-closed for full, scheduled, unavailable-diff, or
  Mermaid-relevant changed scopes
