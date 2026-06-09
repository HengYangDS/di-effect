## ADDED Requirements

### Requirement: Accepted ADR Runtime Guidance Uses Canonical Decision Paths

Accepted ADR Python compatibility guidance MUST be checked through the active CI runtime policy when
it appears under either the canonical accepted decision ADR path or the historical accepted ADR
path.

#### Scenario: relocated accepted ADR compatibility guidance requires the Python authority

- GIVEN an accepted ADR exists under `docs/decisions/adr/accepted/`
- AND the ADR contains Python 3.12 compatibility guidance
- WHEN the CI runtime policy evaluates active runtime guidance surfaces
- THEN it MUST require that guidance to reference
  `.config/tooling/repo/python_portability_authority.toml`
- AND any issue MUST identify the relocated ADR path

#### Scenario: historical accepted ADR compatibility guidance remains governed

- GIVEN an accepted ADR exists under `docs/adr/accepted/`
- AND the ADR contains Python 3.12 compatibility guidance
- WHEN the CI runtime policy evaluates active runtime guidance surfaces
- THEN it MUST require that guidance to reference
  `.config/tooling/repo/python_portability_authority.toml`
- AND any issue MUST identify the historical ADR path
