# kernel Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Governance Kernel Truth Source Consolidation

The repository MUST maintain exactly one canonical pivot-native routing and waiver registry in `system/pivots.toml`. Legacy subject-native (`profile.toml`) or standalone exception (`exceptions.toml`) registries MUST be decommissioned.

#### Scenario: kernel bootstrap resolves waivers from the pivot registry

- GIVEN a governance pivot has declared `waiver` entries in `system/pivots.toml`
- AND the legacy `system/exceptions.toml` file has been moved to archive
- WHEN the governance kernel bootstrap logic loads exceptions via `load_governance_kernel_exceptions()`
- THEN the returned payload MUST include the dynamic projection of those waivers
- AND it MUST remain compatible with existing exception-policy consumers
