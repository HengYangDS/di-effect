# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

#### Scenario: profile checks follow capability contract required fields

- GIVEN a shared transition profile selects a current capability pack
- WHEN the profile is explained or checked
- THEN diagnostics MUST use the selected capability pack contract's required profile fields as the
  readiness boundary
- AND optional contract fields such as root refs, proof ids, command refs, and evidence sink refs
  MUST NOT create warning status by themselves
- AND missing contract-required fields MUST still produce warning status
