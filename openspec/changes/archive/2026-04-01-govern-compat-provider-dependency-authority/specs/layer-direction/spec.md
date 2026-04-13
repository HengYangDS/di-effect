# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Governed Compatibility Capabilities Use One Canonical Authority

Governed compatibility capabilities MUST bind to one canonical authority and MUST call that owner
surface directly instead of introducing second shared passthrough wrappers.

#### Scenario: governed package metadata reuses the canonical owner package

- GIVEN the tracked compatibility-authority policy assigns raw provider dependencies for one
  governed compatibility capability to its canonical owner package
- WHEN another governed package declares Python dependencies for that capability
- THEN it MUST depend on the canonical owner package instead of the raw provider dependency directly
- AND only the authority owner package MAY declare that raw provider dependency in governed package
  metadata
