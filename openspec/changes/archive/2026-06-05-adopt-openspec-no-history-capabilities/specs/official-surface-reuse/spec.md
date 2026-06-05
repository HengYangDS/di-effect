## ADDED Requirements

### Requirement: Official Surface Adoption Evidence Proves Additive Reuse

Repository official-surface reuse governance MUST retain evidence that repo-local OpenSpec helpers
call or validate against official OpenSpec surfaces rather than replacing their semantics.

#### Scenario: helper adoption evidence names the official surface

- GIVEN a repo-local helper claims support for an OpenSpec lifecycle, schema, template, or archive
  operation
- WHEN maintainers record adoption evidence for that helper
- THEN the evidence MUST name the official OpenSpec surface that remains authoritative
- AND it MUST explain which repo-local policy is additive

#### Scenario: adoption evidence rejects alternate authority

- GIVEN a repo-local helper produces results that differ from the official OpenSpec surface
- WHEN maintainers review official-surface reuse evidence
- THEN the official OpenSpec surface MUST remain the semantic authority
- AND any repo-local difference MUST be treated as additive policy, compatibility handling, or a bug
  requiring explicit OpenSpec review
